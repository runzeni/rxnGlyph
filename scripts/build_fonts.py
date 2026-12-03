#!/usr/bin/env python3
"""
Builds the rxnGlyph OpenType (.otf), TrueType (.ttf), and WebFont (.woff2)
typeface family (`rxnGlyph Mesa` and `rxnGlyph Dot`) plus `data/rxnglyph_rom.json`.

Emitter physics:
- Mesa (`colAspect = 1.06`): 1:1 square planar GaAsP/GaP die (`halfX = halfY = 0.395p`,
  `cornerR = 0.02p`) with a central circular wire-bond pad (`holeR = 0.175p`).
- Dot (`colAspect = 1.10`): Circular emitter (`r = 0.405p`).

License: MIT (build script & JSON data) / SIL OFL 1.1 (compiled font binaries).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

ROOT = Path(__file__).resolve().parent.parent
KAPPA = 4.0 * (math.sqrt(2.0) - 1.0) / 3.0

# Shared base 1..7 x 7 Line-Scan LED ROM (Mesa defaults for overridden glyphs)
# Format: (glyph_name, width_cols, rows_top_to_bottom, unicode_codepoints, category, label)
BASE_GLYPHS: List[Tuple[str, int, List[int], List[int], str, str]] = [
    # Spaces
    ("space",       5, [0, 0, 0, 0, 0, 0, 0], [0x0020, 0x00A0], "space", " "),
    ("space.heart", 1, [0, 0, 0, 0, 0, 0, 0], [],               "space", " (heart)"),

    # Numerals (5x7)
    ("zero",  5, [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E], [0x0030], "numeral", "0"),
    ("one",   5, [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E], [0x0031], "numeral", "1"),
    ("two",   5, [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F], [0x0032], "numeral", "2"),
    ("three", 5, [0x0E, 0x11, 0x01, 0x0E, 0x01, 0x11, 0x0E], [0x0033], "numeral", "3"),
    ("four",  5, [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02], [0x0034], "numeral", "4"),
    ("five",  5, [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E], [0x0035], "numeral", "5"),
    ("six",   5, [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E], [0x0036], "numeral", "6"),
    ("seven", 5, [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08], [0x0037], "numeral", "7"),
    ("eight", 5, [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E], [0x0038], "numeral", "8"),
    ("nine",  5, [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C], [0x0039], "numeral", "9"),

    # Uppercase Latin (5x7; mapped to both uppercase & lowercase)
    ("A", 5, [0x0E, 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11], [0x0041, 0x0061], "latin", "A"),
    ("B", 5, [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E], [0x0042, 0x0062], "latin", "B"),
    ("C", 5, [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E], [0x0043, 0x0063], "latin", "C"),
    ("D", 5, [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C], [0x0044, 0x0064], "latin", "D"),
    ("E", 5, [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F], [0x0045, 0x0065], "latin", "E"),
    ("F", 5, [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10], [0x0046, 0x0066], "latin", "F"),
    ("G", 5, [0x0E, 0x11, 0x10, 0x17, 0x11, 0x13, 0x0D], [0x0047, 0x0067], "latin", "G"),
    ("H", 5, [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11], [0x0048, 0x0068], "latin", "H"),
    ("I", 5, [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E], [0x0049, 0x0069], "latin", "I"),
    ("J", 5, [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C], [0x004A, 0x006A], "latin", "J"),
    ("K", 5, [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11], [0x004B, 0x006B], "latin", "K"),
    ("L", 5, [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F], [0x004C, 0x006C], "latin", "L"),
    ("M", 5, [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11], [0x004D, 0x006D], "latin", "M"),
    ("N", 5, [0x11, 0x11, 0x19, 0x15, 0x13, 0x11, 0x11], [0x004E, 0x006E], "latin", "N"),
    ("O", 5, [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E], [0x004F, 0x006F], "latin", "O"),
    ("P", 5, [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10], [0x0050, 0x0070], "latin", "P"),
    ("Q", 5, [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D], [0x0051, 0x0071], "latin", "Q"),
    ("R", 5, [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11], [0x0052, 0x0072], "latin", "R"),
    ("S", 5, [0x0E, 0x11, 0x10, 0x0E, 0x01, 0x11, 0x0E], [0x0053, 0x0073], "latin", "S"),
    ("T", 5, [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04], [0x0054, 0x0074], "latin", "T"),
    ("U", 5, [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E], [0x0055, 0x0075], "latin", "U"),
    ("V", 5, [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04], [0x0056, 0x0076], "latin", "V"),
    ("W", 5, [0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A], [0x0057, 0x0077], "latin", "W"),
    ("X", 5, [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11], [0x0058, 0x0078], "latin", "X"),
    ("Y", 5, [0x11, 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04], [0x0059, 0x0079], "latin", "Y"),
    ("Z", 5, [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F], [0x005A, 0x007A], "latin", "Z"),

    # Multi-language Caption Extensions
    ("Adieresis", 5, [0x0A, 0x00, 0x0E, 0x11, 0x1F, 0x11, 0x11], [0x00C4, 0x00E4], "latin_ext", "Ä"),
    ("Odieresis", 5, [0x0A, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E], [0x00D6, 0x00F6], "latin_ext", "Ö"),
    ("Udieresis", 5, [0x0A, 0x00, 0x11, 0x11, 0x11, 0x11, 0x0E], [0x00DC, 0x00FC], "latin_ext", "Ü"),
    ("Ntilde",    5, [0x0D, 0x12, 0x00, 0x19, 0x15, 0x13, 0x11], [0x00D1, 0x00F1], "latin_ext", "Ñ"),
    ("OE",        7, [0x3F, 0x48, 0x48, 0x4E, 0x48, 0x48, 0x3F], [0x0152, 0x0153], "latin_ext", "Œ"),

    # Punctuation, EXIF & Hearts
    ("quotesingle",         5, [0x03, 0x03, 0x01, 0x02, 0x00, 0x00, 0x00], [0x0027, 0x2019], "symbol", "'"),
    ("quotesingle.compact", 2, [0x03, 0x03, 0x01, 0x02, 0x00, 0x00, 0x00], [],               "symbol", "' (compact)"),
    ("quotedbl",            5, [0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00], [0x0022, 0x201C, 0x201D], "symbol", "\""),
    ("exclam",              3, [0x02, 0x02, 0x02, 0x02, 0x02, 0x00, 0x02], [0x0021],         "symbol", "!"),
    ("exclamdbl",           5, [0x03, 0x03, 0x03, 0x03, 0x03, 0x00, 0x03], [0x203C],         "symbol", "‼"),
    ("exclamdown",          3, [0x02, 0x00, 0x02, 0x02, 0x02, 0x02, 0x02], [0x00A1],         "symbol", "¡"),
    ("question",            5, [0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04], [0x003F],         "symbol", "?"),
    ("period",              2, [0x00, 0x00, 0x00, 0x00, 0x00, 0x03, 0x03], [0x002E],         "symbol", "."),
    ("comma",               2, [0x00, 0x00, 0x00, 0x00, 0x03, 0x01, 0x02], [0x002C],         "symbol", ","),
    ("colon",               2, [0x00, 0x03, 0x03, 0x00, 0x03, 0x03, 0x00], [0x003A],         "symbol", ":"),
    ("hyphen",              4, [0x00, 0x00, 0x00, 0x0F, 0x00, 0x00, 0x00], [0x002D, 0x2010, 0x2212], "symbol", "-"),
    ("underscore",          5, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F], [0x005F],         "symbol", "_"),
    ("equal",               4, [0x00, 0x00, 0x0F, 0x00, 0x0F, 0x00, 0x00], [0x003D],         "symbol", "="),
    ("parenleft",           3, [0x01, 0x02, 0x04, 0x04, 0x04, 0x02, 0x01], [0x0028],         "symbol", "("),
    ("parenright",          3, [0x04, 0x02, 0x01, 0x01, 0x01, 0x02, 0x04], [0x0029],         "symbol", ")"),
    ("slash",               5, [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10], [0x002F],         "symbol", "/"),
    ("plus",                5, [0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00], [0x002B],         "symbol", "+"),
    ("plusminus",           5, [0x04, 0x04, 0x1F, 0x04, 0x04, 0x00, 0x1F], [0x00B1],         "symbol", "±"),
    ("degree",              3, [0x02, 0x05, 0x02, 0x00, 0x00, 0x00, 0x00], [0x00B0],         "symbol", "°"),
    ("ampersand",           5, [0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D], [0x0026],         "symbol", "&"),
    ("percent",             5, [0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03], [0x0025],         "symbol", "%"),
    ("asterisk",            5, [0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00], [0x002A],         "symbol", "*"),
    ("heartwhite",          7, [0x36, 0x49, 0x41, 0x41, 0x22, 0x14, 0x08], [0x2661],         "symbol", "♡"),
    ("heartblack",          7, [0x36, 0x7F, 0x7F, 0x7F, 0x3E, 0x1C, 0x08], [0x2665, 0x2764], "symbol", "♥"),

    # Kanji Date (5x7)
    ("uni5E74", 5, [0x08, 0x0F, 0x12, 0x0F, 0x0A, 0x1F, 0x02], [0x5E74], "kanji", "年"),
    ("uni6708", 5, [0x0F, 0x09, 0x0F, 0x09, 0x0F, 0x09, 0x11], [0x6708], "kanji", "月"),
    ("uni65E5", 5, [0x0F, 0x09, 0x09, 0x0F, 0x09, 0x09, 0x0F], [0x65E5], "kanji", "日"),

    # Japanese Kana & Precomposed Dakuten Forms
    ("uni304B", 6, [0x14, 0x12, 0x3D, 0x12, 0x12, 0x22, 0x04], [0x304B], "kana", "か"),
    ("uni308F", 6, [0x10, 0x36, 0x19, 0x11, 0x31, 0x11, 0x12], [0x308F], "kana", "わ"),
    ("uni3044", 5, [0x10, 0x10, 0x12, 0x11, 0x11, 0x11, 0x08], [0x3044], "kana", "い"),
    ("uni306F", 6, [0x22, 0x2F, 0x22, 0x22, 0x26, 0x2B, 0x26], [0x306F], "kana", "は"),
    ("uni30C1", 6, [0x02, 0x1C, 0x04, 0x3F, 0x04, 0x04, 0x18], [0x30C1], "kana", "チ"),
    ("uni30FC", 5, [0x00, 0x00, 0x00, 0x0F, 0x00, 0x00, 0x00], [0x30FC], "kana", "ー"),
    ("uni30B9", 5, [0x00, 0x1E, 0x02, 0x02, 0x04, 0x0A, 0x11], [0x30B9], "kana", "ス"),
    ("uniFF9E", 3, [0x05, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00], [0xFF9E, 0x309B, 0x3099], "kana", "ﾞ"),
    ("uni30BA", 8, [0x05, 0xF5, 0x10, 0x10, 0x20, 0x50, 0x88], [0x30BA], "kana_precomposed", "ズ"),
    ("uni304A", 6, [0x0A, 0x1D, 0x08, 0x1E, 0x29, 0x29, 0x12], [0x304A], "kana", "お"),
    ("uni3081", 6, [0x24, 0x2E, 0x15, 0x2D, 0x29, 0x29, 0x12], [0x3081], "kana", "め"),
    ("uni3066", 5, [0x1F, 0x04, 0x08, 0x08, 0x08, 0x08, 0x06], [0x3066], "kana", "て"),
    ("uni3067", 9, [0x1F5, 0x045, 0x080, 0x080, 0x080, 0x080, 0x060], [0x3067], "kana_precomposed", "で"),
    ("uni3068", 6, [0x10, 0x11, 0x16, 0x18, 0x20, 0x20, 0x1F], [0x3068], "kana", "と"),
    ("uni3046", 6, [0x1E, 0x00, 0x1E, 0x21, 0x01, 0x02, 0x0C], [0x3046], "kana", "う"),
    ("uni30FB", 4, [0x00, 0x00, 0x00, 0x06, 0x06, 0x00, 0x00], [0x30FB, 0x00B7], "kana", "・"),
]

# Style-specific bitmap/width overrides applied when compiling `rxnGlyph Dot` fonts
DOT_STYLE_OVERRIDES: Dict[str, Tuple[int, List[int]]] = {
    "A":       (5, [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11]),
    "Y":       (5, [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04]),
    "exclam":  (4, [0x03, 0x03, 0x03, 0x03, 0x03, 0x00, 0x03]),
    "uniFF9E": (3, [0x02, 0x05, 0x02, 0x00, 0x00, 0x00, 0x00]),
    "uni30BA": (8, [0x02, 0xF5, 0x12, 0x10, 0x20, 0x50, 0x88]),
    "uni3067": (8, [0xFA, 0x25, 0x42, 0x40, 0x40, 0x40, 0x30]),
}


def glyphs_for_style(mesa: bool) -> List[Tuple[str, int, List[int], List[int], str, str]]:
    if mesa:
        return list(BASE_GLYPHS)
    out = []
    for gname, w, rows, cps, cat, label in BASE_GLYPHS:
        if gname in DOT_STYLE_OVERRIDES:
            w, rows = DOT_STYLE_OVERRIDES[gname]
        out.append((gname, w, rows, cps, cat, label))
    return out


def draw_rounded_rect_cubic(pen, cx: float, cy: float, hx: float, hy: float, r: float, clockwise: bool) -> None:
    r = min(r, hx, hy)
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy

    if r <= 1e-4:
        if not clockwise:
            pen.moveTo((x0, y0))
            pen.lineTo((x1, y0))
            pen.lineTo((x1, y1))
            pen.lineTo((x0, y1))
            pen.closePath()
        else:
            pen.moveTo((x0, y0))
            pen.lineTo((x0, y1))
            pen.lineTo((x1, y1))
            pen.lineTo((x1, y0))
            pen.closePath()
        return

    k = r * KAPPA
    if not clockwise:
        pen.moveTo((x0 + r, y0))
        pen.lineTo((x1 - r, y0))
        pen.curveTo((x1 - r + k, y0), (x1, y0 + r - k), (x1, y0 + r))
        pen.lineTo((x1, y1 - r))
        pen.curveTo((x1, y1 - r + k), (x1 - r + k, y1), (x1 - r, y1))
        pen.lineTo((x0 + r, y1))
        pen.curveTo((x0 + r - k, y1), (x0, y1 - r + k), (x0, y1 - r))
        pen.lineTo((x0, y0 + r))
        pen.curveTo((x0, y0 + r - k), (x0 + r - k, y0), (x0 + r, y0))
        pen.closePath()
    else:
        pen.moveTo((x0 + r, y0))
        pen.curveTo((x0 + r - k, y0), (x0, y0 + r - k), (x0, y0 + r))
        pen.lineTo((x0, y1 - r))
        pen.curveTo((x0, y1 - r + k), (x0 + r - k, y1), (x0 + r, y1))
        pen.lineTo((x1 - r, y1))
        pen.curveTo((x1 - r + k, y1), (x1, y1 - r + k), (x1, y1 - r))
        pen.lineTo((x1, y0 + r))
        pen.curveTo((x1, y0 + r - k), (x1 - r + k, y0), (x1 - r, y0))
        pen.lineTo((x0 + r, y0))
        pen.closePath()


def draw_circle_cubic(pen, cx: float, cy: float, r: float, clockwise: bool = False) -> None:
    draw_rounded_rect_cubic(pen, cx, cy, r, r, r, clockwise=clockwise)


def draw_emitter_cubic(pen, cx: float, cy: float, pitch_y: float, mesa: bool) -> None:
    if mesa:
        half = pitch_y * 0.395
        cr = pitch_y * 0.020
        draw_rounded_rect_cubic(pen, cx, cy, half, half, cr, clockwise=False)
        hole_r = pitch_y * 0.175
        draw_circle_cubic(pen, cx, cy, hole_r, clockwise=True)
    else:
        r = pitch_y * 0.405
        draw_circle_cubic(pen, cx, cy, r, clockwise=False)


def draw_notdef_cubic(pen, pitch_x: float, pitch_y: float) -> None:
    x0 = 0.5 * pitch_x + pitch_y * 0.12
    x1 = 5.5 * pitch_x - pitch_y * 0.12
    y0 = pitch_y * 0.12
    y1 = 7.0 * pitch_y - pitch_y * 0.12
    t = pitch_y * 0.35
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
    draw_rounded_rect_cubic(pen, cx, cy, hx, hy, pitch_y * 0.02, clockwise=False)
    draw_rounded_rect_cubic(pen, cx, cy, hx - t, hy - t, pitch_y * 0.02, clockwise=True)


def build_feature_code(pitch_x: int, non_space_names: List[str], mesa: bool) -> str:
    non_space_cls = " ".join(non_space_names)
    if mesa:
        space_bang_rule = "    sub space exclam exclam by exclamdbl;"
        dakuten_kern = f"    pos uni30B9 uniFF9E {-pitch_x};"
    else:
        space_bang_rule = "    sub space exclam exclam by exclam;"
        dakuten_kern = f"    pos [uni30B9 uni3066] uniFF9E {-pitch_x};"

    return f"""
languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem kana dflt;
languagesystem hani dflt;

@HEART = [heartwhite heartblack];
@NONSPACE = [{non_space_cls}];

feature ccmp {{
    sub uni30B9 uniFF9E by uni30BA;
    sub uni3066 uniFF9E by uni3067;
}} ccmp;

feature liga {{
{space_bang_rule}
    sub exclam exclam by exclamdbl;
}} liga;

feature kern {{
    pos @NONSPACE @HEART {pitch_x};
    pos @HEART @NONSPACE {pitch_x};
{dakuten_kern}
}} kern;

feature calt {{
    sub @HEART space' by space.heart;
    sub space' @HEART by space.heart;
}} calt;
"""


def build_variant(style_key: str, is_ttf: bool) -> Path:
    mesa = style_key == "Mesa"
    upm = 1000
    pitch_y = 120
    pitch_x = 127 if mesa else 132
    ascender = 7 * pitch_y          # 840
    descender = -(upm - ascender)   # -160

    family_name = f"rxnGlyph {style_key}"
    style_name = "Regular"
    ps_name = f"rxnGlyph{style_key}-Regular"
    full_name = f"{family_name} {style_name}"
    version = "1.000"

    glyphs = glyphs_for_style(mesa=mesa)
    glyph_order = [".notdef"] + [g[0] for g in glyphs]
    cmap: Dict[int, str] = {}
    for gname, _, _, cps, _, _ in glyphs:
        for cp in cps:
            cmap[cp] = gname

    fb = FontBuilder(upm, isTTF=is_ttf)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)

    metrics: Dict[str, Tuple[int, int]] = {}
    charstrings = {}
    tt_glyphs = {}

    notdef_adv = 6 * pitch_x
    if is_ttf:
        tt_pen = TTGlyphPen(None)
        q_pen = Cu2QuPen(tt_pen, max_err=0.8, reverse_direction=True)
        draw_notdef_cubic(q_pen, pitch_x, pitch_y)
        tt_glyphs[".notdef"] = tt_pen.glyph()
    else:
        t2_pen = T2CharStringPen(notdef_adv, None)
        draw_notdef_cubic(t2_pen, pitch_x, pitch_y)
        charstrings[".notdef"] = t2_pen.getCharString()
    metrics[".notdef"] = (notdef_adv, int(round(0.5 * pitch_x)))

    for gname, width_cols, rows, _, _, _ in glyphs:
        adv = (width_cols + 1) * pitch_x
        lsb_pad = 0.5 * pitch_x
        first_on_col = None

        if is_ttf:
            tt_pen = TTGlyphPen(None)
            pen = Cu2QuPen(tt_pen, max_err=0.7, reverse_direction=True)
        else:
            t2_pen = T2CharStringPen(adv, None)
            pen = t2_pen

        for r_idx, row_bits in enumerate(rows):
            cy = (6 - r_idx + 0.5) * pitch_y
            for c_idx in range(width_cols):
                if (row_bits & (1 << (width_cols - 1 - c_idx))) != 0:
                    if first_on_col is None or c_idx < first_on_col:
                        first_on_col = c_idx
                    cx = lsb_pad + (c_idx + 0.5) * pitch_x
                    draw_emitter_cubic(pen, cx, cy, pitch_y, mesa=mesa)

        if is_ttf:
            tt_glyphs[gname] = tt_pen.glyph()
        else:
            charstrings[gname] = t2_pen.getCharString()

        if first_on_col is None:
            lsb = 0
        else:
            half_x = pitch_y * (0.395 if mesa else 0.405)
            lsb = int(round(lsb_pad + (first_on_col + 0.5) * pitch_x - half_x))
        metrics[gname] = (adv, lsb)

    if is_ttf:
        fb.setupGlyf(tt_glyphs)
    else:
        fb.setupCFF(
            ps_name,
            {"FullName": full_name, "FamilyName": family_name, "Weight": style_name},
            charstrings,
            {},
        )

    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ascender, descent=descender, lineGap=80)
    fb.setupNameTable(
        {
            "copyright": "Copyright (c) 2026 Runze Ni. Licensed under SIL Open Font License 1.1.",
            "familyName": family_name,
            "styleName": style_name,
            "uniqueFontIdentifier": f"{version};RXN;{ps_name}",
            "fullName": full_name,
            "version": f"Version {version}",
            "psName": ps_name,
            "designer": "Runze Ni",
            "manufacturer": "Runze Ni",
            "designerURL": "https://github.com/runzeni/rxnGlyph",
            "vendorURL": "https://github.com/runzeni/SpektraCam",
            "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
            "licenseInfoURL": "https://openfontlicense.org",
        }
    )
    fb.setupOS2(
        version=4,
        sTypoAscender=ascender,
        sTypoDescender=descender,
        sTypoLineGap=80,
        usWinAscent=ascender + 20,
        usWinDescent=abs(descender),
        sxHeight=ascender,
        sCapHeight=ascender,
        achVendID="RXN ",
        fsSelection=0x0040 | 0x0080,
    )
    fb.setupPost(isFixedPitch=0)

    non_space_names = [
        g[0] for g in glyphs
        if g[4] not in ("space",) and g[0] not in ("heartwhite", "heartblack")
    ]
    fea_code = build_feature_code(pitch_x, non_space_names, mesa=mesa)
    addOpenTypeFeaturesFromString(fb.font, fea_code)

    ext = "ttf" if is_ttf else "otf"
    out_dir = ROOT / "fonts" / ext
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{ps_name}.{ext}"
    fb.save(out_path)

    if is_ttf:
        woff2_dir = ROOT / "fonts" / "woff2"
        woff2_dir.mkdir(parents=True, exist_ok=True)
        woff2_path = woff2_dir / f"{ps_name}.woff2"
        fb.font.flavor = "woff2"
        fb.font.save(woff2_path)

    return out_path


def pattern_rows(width_cols: int, rows: List[int]) -> List[str]:
    return [
        "".join("#" if (r & (1 << (width_cols - 1 - c))) != 0 else "." for c in range(width_cols))
        for r in rows
    ]


def export_rom_json() -> Path:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_path = data_dir / "rxnglyph_rom.json"

    base_map = {g[0]: g for g in BASE_GLYPHS}
    glyph_entries = []
    for gname, width_cols, rows, cps, category, label in BASE_GLYPHS:
        if category in ("space", "kana_precomposed") or gname.endswith(".compact"):
            continue
        glyph_entries.append(
            {
                "name": gname,
                "label": label,
                "category": category,
                "codepoints": [f"U+{cp:04X}" for cp in cps],
                "width": width_cols,
                "height": 7,
                "rows_hex": [f"0x{r:02X}" for r in rows],
                "rows": rows,
                "pattern": pattern_rows(width_cols, rows),
            }
        )

    overrides_payload = {}
    for gname in ("A", "Y", "exclam", "uniFF9E"):
        _, mw, mrows, cps, _, label = base_map[gname]
        dw, drows = DOT_STYLE_OVERRIDES[gname]
        overrides_payload[label] = {
            "name": gname,
            "codepoints": [f"U+{cp:04X}" for cp in cps],
            "mesa": {
                "width": mw,
                "rows_hex": [f"0x{r:02X}" for r in mrows],
                "rows": mrows,
                "pattern": pattern_rows(mw, mrows),
            },
            "dot": {
                "width": dw,
                "rows_hex": [f"0x{r:02X}" for r in drows],
                "rows": drows,
                "pattern": pattern_rows(dw, drows),
            },
        }

    payload = {
        "name": "rxnGlyph",
        "version": "1.0.0",
        "license": {
            "data_and_code": "MIT",
            "compiled_fonts": "OFL-1.1",
        },
        "matrix": {
            "rows": 7,
            "min_cols": 1,
            "max_cols": 7,
            "inter_glyph_gap_cols": 1,
            "space_cols": 5,
            "heart_adjacent_space_cols": 1,
            "heart_nonspace_margin_cols": 2,
            "dakuten_kern_cols": -1,
            "dakuten_kern_exceptions": {"mesa": ["て"]},
        },
        "styles": {
            "mesa": {
                "col_aspect": 1.06,
                "half_x_per_pitch_y": 0.395,
                "half_y_per_pitch_y": 0.395,
                "corner_radius_per_pitch_y": 0.020,
                "center_cutout_shape": "circle",
                "center_cutout_radius_per_pitch_y": 0.175,
            },
            "dot": {
                "col_aspect": 1.10,
                "radius_per_pitch_y": 0.405,
            },
        },
        "overrides": overrides_payload,
        "glyphs": glyph_entries,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def main() -> None:
    json_path = export_rom_json()
    print(f"Wrote {json_path.relative_to(ROOT)}")
    for style in ("Mesa", "Dot"):
        otf_path = build_variant(style, is_ttf=False)
        ttf_path = build_variant(style, is_ttf=True)
        print(f"Built {otf_path.relative_to(ROOT)}, {ttf_path.relative_to(ROOT)}, and woff2")


if __name__ == "__main__":
    main()
