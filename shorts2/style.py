"""Route identity for Shorts (from 2026-11-17): Whiteout (light) and Blue hour (dark), the same look as the explorer.

Every new Short after the current Buffer queue uses this module for colour and type. Rules (Tyson, standing):
no default sans, no off-white paper, no orange; no serif headlines, tiny letter-spaced capitals, hairline dividers or
chart cards. Type (Tyson's pick, 2026-11-17): Funnel Display for titles, Funnel Sans for text, Martian Mono for figures.
Then = wireframe, now = lit solid; numbers are tied to places with leader lines; the sea is small stepped cubes.

    from style import MODE, font
    M = MODE['dark']; f = font('display', 120)
"""
from pathlib import Path
from PIL import ImageFont

FONTS = Path(__file__).resolve().parent / "fonts"

MODE = {
    "light": dict(name="Whiteout", bg="#E3E9F0", bg_top="#D3DCE6", bg_bottom="#DCE3EA", land="#F4F7FB", neighbour="#D9DBE0", border="#7E92AE",
                  ink="#0A1322", ink2="#3D4B60", ink3="#55647B", accent="#1E3CFF", on_accent="#FFFFFF", spike="#22325C", wire="#1E3CFF",
                  glass=(255, 255, 255, 188), glass_line=(10, 19, 34, 23), less="#D9799F", more="#2D50D9",
                  vox=["#CFDAE6", "#D7E1EB", "#E0E8F0", "#EAF0F6"], vox_side="#B9C8D9"),
    # third theme (2026-12-04, Tyson: split new Shorts 33/33/33 across themes for variety): deep teal night, mint and violet; no orange, no paper
    "aurora": dict(name="Aurora", bg="#06201F", bg_top="#03161A", bg_bottom="#0F4A45", land="#15403C", neighbour="#0E2A28", border="#7FD6C2",
                   ink="#ECFFF8", ink2="#B5E6D8", ink3="#7FB9A9", accent="#7CF5C8", on_accent="#03161A", spike="#EFFFF9", wire="#9FFFE0",
                   glass=(4, 26, 26, 160), glass_line=(230, 255, 246, 36), less="#C9A6FF", more="#7CF5C8",
                   vox=["#0B302D", "#0F3B37", "#154842", "#1E5A52"], vox_side="#03161A"),
    # fourth theme (2026-12-04, Tyson asked for an adventure-film map look): parchment, sepia ink, deep red route. Breaks the
    # "no paper" rule on purpose, for this theme only; still no orange.
    "expedition": dict(name="Expedition", bg="#E8DCC2", bg_top="#E8DCC2", bg_bottom="#D8C8A6", land="#D6C39C", neighbour="#CDBB95", border="#5A4630",
                       ink="#2E2014", ink2="#4E3B27", ink3="#6E5A44", accent="#2E2014", on_accent="#F3EAD6", spike="#2E2014", wire="#9E2B25",
                       glass=(243, 234, 214, 225), glass_line=(46, 32, 20, 40), less="#9E2B25", more="#2E2014",
                       vox=["#D6C39C", "#CDBB95", "#C4B28B", "#BBA982"], vox_side="#8F7B5E"),
    # Terry Fox (2026-12-04, Tyson: "Canadian aesthetic colours to honour the hero"): flag red on white, no other colour
    "canada": dict(name="Maple", bg="#FBF6F4", bg_top="#FBF6F4", bg_bottom="#F3E6E3", land="#FFFFFF", neighbour="#F1E4E1", border="#D52B1E",
                   ink="#1C1214", ink2="#4E3236", ink3="#6E5458", accent="#D52B1E", on_accent="#FFFFFF", spike="#D52B1E", wire="#D52B1E",
                   glass=(255, 255, 255, 222), glass_line=(213, 43, 30, 40), less="#D52B1E", more="#1C1214",
                   vox=["#FFFFFF", "#F7ECEA", "#F0DEDB", "#E8CFCB"], vox_side="#D9B9B4"),
    "dark": dict(name="Blue hour", bg="#0B1A3D", bg_top="#071330", bg_bottom="#3E63A0", land="#2B4776", neighbour="#1C2638", border="#A9C3EA",
                 ink="#F2F7FF", ink2="#BFD0EA", ink3="#8EA6CC", accent="#BDEBFF", on_accent="#071330", spike="#F2F8FF", wire="#D7F1FF",
                 glass=(8, 19, 48, 158), glass_line=(234, 247, 255, 36), less="#F09AC4", more="#8FBDF2",
                 vox=["#11264F", "#162E5C", "#1D3A6E", "#2C5190"], vox_side="#08163A"),
}


FUNNEL = False   # True: render with Funnel Display/Sans + Martian Mono (Shorts made before 2026-12-05)
OLDMAP = False   # set by a renderer for the Expedition theme: every kind maps to IM FELL English (old-map lettering)


def font(kind: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    """kind: 'display' (Hind Bold), 'ui' (Hind Medium), 'mono' (Hind, equal-width digits, figures); 'sc' / 'italic' fall back to 'ui'.
    With OLDMAP on: display/mono -> IM FELL English Roman, ui/italic -> Italic, sc -> small caps (OFL, Igino Marini)."""
    if OLDMAP:
        name = {"display": "IMFeENrm28P.ttf", "mono": "IMFeENrm28P.ttf", "sc": "IMFeENsc28P.ttf"}.get(kind, "IMFeENit28P.ttf")
        return ImageFont.truetype(str(FONTS / name), int(round(size * 1.12)))
    kind = "ui" if kind in ("sc", "italic") else kind
    if FUNNEL:   # the 2026-11-17 type, kept for re-rendering older Shorts exactly
        name = {"display": "FunnelDisplay-Variable.ttf", "ui": "FunnelSans-Variable.ttf"}.get(kind, "MartianMono-Variable.ttf")
        f = ImageFont.truetype(str(FONTS / name), size)
        f.set_variation_by_axes([weight or {"display": 640, "ui": 500}.get(kind, 450)])
        return f
    # Frutiger-style (Tyson, 2026-12-05): Hind for everything; figures use Hind with equal-width digits so counters don't shift
    w = weight or {"display": 700, "ui": 500}.get(kind, 600)
    cut = "Bold" if w >= 650 else "SemiBold" if w >= 560 else "Medium" if w >= 470 else "Regular"
    return ImageFont.truetype(str(FONTS / (("HindTabular-" if kind == "mono" else "Hind-") + cut + ".ttf")), size)
