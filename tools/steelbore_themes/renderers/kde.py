# SPDX-FileCopyrightText: 2026 Mohamed Hammad <Mohamed.Hammad@SpacecraftSoftware.org>
# SPDX-License-Identifier: GPL-3.0-or-later
"""KDE Plasma - theme renderer.

Renders Steelbore palette themes into the KDE Plasma colour-scheme INI format
(``.colors``). KDE reads this file's name for display in some versions, so
the target's ``render`` names each output ``themes/<slug>.colors``; the
``Name=`` key inside carries the theme's display name and doubles as the
value ``[General] ColorScheme=`` must repeat.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from steelbore_themes.core import contrast_ratio
from steelbore_themes.renderers import Archive, Target

if TYPE_CHECKING:
    from collections.abc import Mapping

    from steelbore_themes.core import Theme


def _rgb(theme: Theme, role: str) -> str:
    r, g, b = theme.rgb(role)
    return f"{r},{g},{b}"


# WCAG 2.2 SC 1.4.3 floor for normal-size text. A colour scheme's foreground
# slots colour ordinary UI text (window titles, labels, list rows), never
# only large text, so every one must clear it on each fill it can sit on.
_TEXT_FLOOR = 4.5


def _text_role(theme: Theme, role: str, fills: tuple[str, ...], fallback: str) -> str:
    """``role`` if it clears the text floor on every fill, else ``fallback``.

    The Standard's rule for a restricted pairing (§11.0.1): where a status or
    structure colour is too dim for normal text on a fill, the text is the
    readable role and the hue survives as an icon or border only. ``fills``
    are role names (the section's normal and alternate backgrounds).
    """
    # A §11.5 fidelity palette reproduces its upstream scheme verbatim and is
    # non-conforming by design (Solarized Light's own body text is 4.13:1),
    # so its role mapping is never adjusted.
    if theme.is_fidelity:
        return role
    worst = min(contrast_ratio(theme.roles[role], theme.roles[f]) for f in fills)
    return role if worst >= _TEXT_FLOOR else fallback


def _fg_active(theme: Theme) -> str:
    """``ForegroundActive`` — the text-safe accent, since it sits on a fill."""
    return _rgb(theme, "accent" if theme.text_safe_accent == theme.accent else "structure")


def _section(
    theme: Theme,
    *,
    bg_normal: str,
    bg_alt: str,
    fg_normal: str,
    fg_active: str,
    fills: tuple[str, ...],
) -> list[str]:
    """One ``[Colors:*]``-shaped block of eleven keys, minus the header line.

    ``fg_active`` is the text-safe accent used for ``ForegroundActive``; the
    other foreground slots follow the fixed role mapping the format notes
    specify — structure carries inactive/link/visited/hover, the three
    status roles carry negative/neutral/positive, and focus carries the
    decoration-focus key.

    ``fills`` names both background roles of the section: KDE draws text on
    the alternate one too (headings, alternating rows). A text slot whose
    role falls below the text floor on either becomes ``foreground``
    (``_text_role``); the decoration keys are non-text and keep their roles.
    """

    def text(role: str) -> str:
        return _rgb(theme, _text_role(theme, role, fills, "foreground"))

    return [
        f"BackgroundNormal={bg_normal}",
        f"BackgroundAlternate={bg_alt}",
        f"ForegroundNormal={fg_normal}",
        f"ForegroundInactive={text('structure')}",
        f"ForegroundActive={fg_active}",
        f"ForegroundLink={text('structure')}",
        f"ForegroundVisited={text('structure')}",
        f"ForegroundNegative={text('error')}",
        f"ForegroundNeutral={text('warning')}",
        f"ForegroundPositive={text('success')}",
        f"DecorationFocus={_rgb(theme, 'focus')}",
        f"DecorationHover={_rgb(theme, 'structure')}",
    ]


def render(theme: Theme) -> Mapping[str, str]:
    """One ``themes/<slug>.colors`` per theme."""
    lines = [theme.header("KDE Plasma colour scheme", comment="#").rstrip("\n"), ""]

    fg_active = _fg_active(theme)

    lines += [
        "[General]",
        f"ColorScheme={theme.name}",
        f"Name={theme.name}",
        "shadeSortColumn=true",
        "",
        "[KDE]",
        "contrast=7",
        "",
        "[WM]",
        f"activeBackground={_rgb(theme, 'background')}",
        f"activeBlend={_rgb(theme, 'background')}",
        f"activeForeground={_rgb(theme, 'foreground')}",
        f"inactiveBackground={_rgb(theme, 'surface')}",
        f"inactiveBlend={_rgb(theme, 'surface')}",
        # An inactive title is normal-size text on the surface fill.
        f"inactiveForeground={_rgb(theme, _text_role(theme, 'structure', ('surface',), 'foreground'))}",
        "",
    ]

    # [Colors:Window] - main window chrome: canvas, body text. The alternate
    # (headings, alternating rows) is the alternate surface, not the surface:
    # every text role clears 4.5:1 on it, so links and status text keep their
    # colours on both fills (on the surface, structure and error do not).
    lines += ["[Colors:Window]"]
    lines += _section(
        theme,
        bg_normal=_rgb(theme, "background"),
        bg_alt=_rgb(theme, "surface-alt"),
        fg_normal=_rgb(theme, "foreground"),
        fg_active=fg_active,
        fills=("background", "surface-alt"),
    )
    lines.append("")

    # [Colors:View] - list/text views sit on the alternate surface.
    lines += ["[Colors:View]"]
    lines += _section(
        theme,
        bg_normal=_rgb(theme, "surface-alt"),
        bg_alt=_rgb(theme, "background"),
        fg_normal=_rgb(theme, "foreground"),
        fg_active=fg_active,
        fills=("surface-alt", "background"),
    )
    lines.append("")

    # [Colors:Button] - buttons: surface fill, body text.
    lines += ["[Colors:Button]"]
    lines += _section(
        theme,
        bg_normal=_rgb(theme, "surface"),
        bg_alt=_rgb(theme, "background"),
        fg_normal=_rgb(theme, "foreground"),
        fg_active=fg_active,
        fills=("surface", "background"),
    )
    lines.append("")

    # [Colors:Selection] - accent fill; text is the canvas on top of it, the
    # same verified pairing measured the other way round. Where the accent is
    # text-restricted (Steelbore Blue's Electric Blue, 3.91:1 on its canvas)
    # the canvas fails on it too, so the fill is the text-safe accent.
    sel_fill = "accent" if theme.text_safe_accent == theme.accent else "structure"

    def sel(role: str) -> str:
        return _rgb(theme, _text_role(theme, role, (sel_fill, "focus"), "background"))

    lines += ["[Colors:Selection]"]
    lines += [
        f"BackgroundNormal={_rgb(theme, sel_fill)}",
        f"BackgroundAlternate={_rgb(theme, 'focus')}",
        f"ForegroundNormal={_rgb(theme, 'background')}",
        # Every text slot sits on the accent (or focus) fill, where most
        # foregrounds fail: each falls back to the canvas, the pairing above.
        f"ForegroundInactive={sel('foreground')}",
        f"ForegroundLink={_rgb(theme, 'background')}",
        f"ForegroundVisited={_rgb(theme, 'background')}",
        f"ForegroundNegative={sel('error')}",
        f"ForegroundNeutral={sel('warning')}",
        f"ForegroundPositive={sel('success')}",
        f"DecorationFocus={_rgb(theme, 'focus')}",
        f"DecorationHover={_rgb(theme, 'structure')}",
        "",
    ]

    # [Colors:Tooltip] - surface fill, body text.
    lines += ["[Colors:Tooltip]"]
    lines += _section(
        theme,
        bg_normal=_rgb(theme, "surface"),
        bg_alt=_rgb(theme, "surface-alt"),
        fg_normal=_rgb(theme, "foreground"),
        fg_active=fg_active,
        fills=("surface", "surface-alt"),
    )
    lines.append("")

    # [Colors:Complementary] - the alternate surface, standing in for a
    # secondary panel band (KDE's "complementary" colour set); its alternate
    # is the canvas, where every text role reads (on the surface, not all do).
    lines += ["[Colors:Complementary]"]
    lines += _section(
        theme,
        bg_normal=_rgb(theme, "surface-alt"),
        bg_alt=_rgb(theme, "background"),
        fg_normal=_rgb(theme, "foreground"),
        fg_active=fg_active,
        fills=("surface-alt", "background"),
    )
    lines.append("")

    # [Colors:Header] - panel/header bars: surface fill, body text.
    lines += ["[Colors:Header]"]
    lines += _section(
        theme,
        bg_normal=_rgb(theme, "surface"),
        bg_alt=_rgb(theme, "background"),
        fg_normal=_rgb(theme, "foreground"),
        fg_active=fg_active,
        fills=("surface", "background"),
    )
    lines.append("")

    return {f"themes/{theme.slug}.colors": "\n".join(lines)}


TARGET = Target(
    id="kde",
    target_dir="Desktops/KDE_Plasma",
    render=render,
    supports_mono=False,
    legacy_files=("Spacecraft-Software.colors",),
    archives=(
        Archive(
            path="Desktops/spacecraft-software-kde_plasma.zip",
            fmt="zip",
            entries=(("themes", "themes"), ("INSTALL.md", "INSTALL.md")),
        ),
        Archive(
            path="Desktops/spacecraft-software-kde-plasma-theme.tar.gz",
            fmt="tar.gz",
            entries=(("themes", "themes"), ("INSTALL.md", "INSTALL.md")),
        ),
    ),
    description="KDE Plasma colour schemes (include themes/<slug>.colors)",
)
