#!/usr/bin/env python3
"""
Renders the four succinct bilingual (Simplified Chinese / English) nasaglyph plates:
- specimen/rxnglyph_specimen.png        (1.0 Specimen + Demo)
- specimen/rxnglyph_sentences.png       (2.0 Real-Sentence 35mm vs. ROM)
- specimen/rxnglyph_characters_mesa.png (3.0 Character-by-Character Mesa)
- specimen/rxnglyph_characters_dot.png  (4.0 Character-by-Character Dot)

Reads `data/rxnglyph_rom.json` directly and uses 100% SIL OFL 1.1 typography.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROM = ROOT / "data" / "rxnglyph_rom.json"

# Calibrated nasaglyph v1.1 Swatches
C_PAPER = (247, 246, 241)       # #F7F6F1 Archival Warm Paper
C_BONE = (242, 240, 230)        # #F2F0E6 Bone Enamel
C_INK = (20, 20, 19)            # #141413 Deep Archival Carbon
C_MUTED = (112, 109, 102)       # #706D66 Muted Neutral
C_VERMILION = (217, 56, 30)     # #D9381E Archival Vermilion (only on light paper)
C_RULE_PRI = (46, 46, 44)       # Primary structural rule
C_RULE_SUB = (218, 217, 212)    # Secondary hairline (~13% ink)
C_V_GRID = (239, 193, 184)      # Light paper tint of vermilion grid (~28%)
C_V_BORDER = (231, 147, 132)    # Light paper tint of vermilion border (~52%)
C_PIN_OFF = (202, 198, 189)     # Inactive pin dots on specimen paper
C_CROP_BORDER = (182, 179, 172) # Crop border hairline
C_FILM_BG = (18, 18, 17)        # Dark film tile ground
C_FILM_OFF = (42, 41, 38)       # Inactive dot on dark comparison tile
C_MESA_LED = (255, 209, 66)     # 586 nm Yellow planar mesa
C_MESA_HOLE = (64, 44, 12)      # Wire-bond contact pad
C_DOT_LED = (255, 196, 54)      # 592 nm Amber circular LED


class FontSet:
    def __init__(self, fonts_dir: Path) -> None:
        self.inter_path = str(fonts_dir / "Inter-VF.ttf")
        self.sc_path = str(fonts_dir / "NotoSansSC-VF.ttf")
        self.jp_path = str(fonts_dir / "NotoSansJP-VF.ttf")
        self._cache: Dict[Tuple[str, int, int], ImageFont.FreeTypeFont] = {}

    def get(self, kind: str, size: int, weight: int) -> ImageFont.FreeTypeFont:
        key = (kind, size, weight)
        if key not in self._cache:
            if kind == "inter":
                f = ImageFont.truetype(self.inter_path, size)
                opsz = max(14, min(32, int(round(size * 0.5))))
                f.set_variation_by_axes([opsz, weight])
            elif kind == "sc":
                f = ImageFont.truetype(self.sc_path, size)
                f.set_variation_by_axes([weight])
            else:
                f = ImageFont.truetype(self.jp_path, size)
                f.set_variation_by_axes([weight])
            self._cache[key] = f
        return self._cache[key]


def char_font_kind(ch: str, cjk_kind: str = "sc") -> str:
    o = ord(ch)
    if ch in ("♡", "♥", "❤", "‼", "ﾞ", "゛", "・", "ー"):
        return "jp"
    if 0x3040 <= o <= 0x30FF or 0xFF60 <= o <= 0xFFEF:
        return "jp"
    if 0x4E00 <= o <= 0x9FFF:
        return cjk_kind
    return "inter"


def split_runs(text: str, cjk_kind: str = "sc") -> List[Tuple[str, str]]:
    if not text:
        return []
    runs: List[Tuple[str, str]] = []
    cur_kind = char_font_kind(text[0], cjk_kind)
    buf = [text[0]]
    for ch in text[1:]:
        k = char_font_kind(ch, cjk_kind)
        if k == cur_kind:
            buf.append(ch)
        else:
            runs.append((cur_kind, "".join(buf)))
            cur_kind = k
            buf = [ch]
    runs.append((cur_kind, "".join(buf)))
    return runs


def measure_bi(fonts: FontSet, text: str, size: int, weight: int, cjk_kind: str = "sc") -> int:
    total = 0
    for kind, seg in split_runs(text, cjk_kind):
        f = fonts.get(kind, size, weight)
        bb = f.getbbox(seg)
        total += (bb[2] - bb[0]) if bb else 0
    # Add actual advance width
    adv_sum = 0
    for kind, seg in split_runs(text, cjk_kind):
        f = fonts.get(kind, size, weight)
        adv_sum += int(round(f.getlength(seg)))
    return max(total, adv_sum)


def draw_bi(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    text: str,
    x: float,
    y_top: float,
    size: int,
    weight: int,
    color: Tuple[int, int, int],
    align_right: bool = False,
    cjk_kind: str = "sc",
) -> float:
    runs = split_runs(text, cjk_kind)
    total_w = sum(fonts.get(k, size, weight).getlength(seg) for k, seg in runs)
    cur_x = (x - total_w) if align_right else x
    base_asc, _ = fonts.get("inter", size, weight).getmetrics()
    baseline_y = y_top + base_asc
    for k, seg in runs:
        f = fonts.get(k, size, weight)
        asc, _ = f.getmetrics()
        draw.text((cur_x, baseline_y - asc), seg, font=f, fill=color)
        cur_x += f.getlength(seg)
    return cur_x


def load_rom(rom_path: Path) -> dict:
    return json.loads(rom_path.read_text(encoding="utf-8"))


class ROMLookup:
    def __init__(self, rom: dict) -> None:
        self.rom = rom
        self.base: Dict[str, Tuple[int, List[int]]] = {}
        for g in rom["glyphs"]:
            self.base[g["label"]] = (g["width"], g["rows"])
        self.overrides: Dict[str, dict] = rom["overrides"]

    def glyph(
        self,
        ch: str,
        style: str = "mesa",
        prev: Optional[str] = None,
        nxt: Optional[str] = None,
    ) -> Tuple[int, List[int]]:
        if ch == " ":
            near_h = prev in ("♡", "♥", "❤") or nxt in ("♡", "♥", "❤")
            return (1 if near_h else 5, [0] * 7)
        key = "ﾞ" if ch == "゛" else ch
        if key in self.overrides:
            ov = self.overrides[key][style]
            return (ov["width"], ov["rows"])
        if ch == "❤":
            ch = "♥"
        if ch == "·":
            ch = "・"
        if ch == "’":
            ch = "'"
        if ch in ("“", "”"):
            ch = "\""
        up = ch.upper()
        if key in self.base:
            return self.base[key]
        if up in self.base:
            return self.base[up]
        return (5, [0] * 7)

    def expand_tokens(self, text: str, style: str = "mesa", is_date: bool = False) -> List[str]:
        chars = list(text)
        out: List[str] = []
        i = 0
        while i < len(chars):
            if i + 2 < len(chars) and chars[i] == " " and chars[i + 1] == "!" and chars[i + 2] == "!":
                out.append("!" if style == "dot" else "‼")
                i += 3
                continue
            if i + 1 < len(chars) and chars[i] == "!" and chars[i + 1] == "!":
                out.append("‼")
                i += 2
                continue
            if is_date and i + 1 < len(chars) and chars[i] == " " and chars[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            if chars[i] == "ズ":
                out.extend(["ス", "ﾞ"])
            elif chars[i] == "で":
                out.extend(["て", "ﾞ"])
            else:
                out.append(chars[i])
            i += 1
        return out

    def layout(self, text: str, style: str = "mesa", is_date: bool = False) -> Tuple[List[Tuple[str, int, List[int], int]], int]:
        toks = self.expand_tokens(text, style=style, is_date=is_date)
        if not toks:
            return ([], 0)
        items = []
        cursor = 0
        for i, ch in enumerate(toks):
            prev = toks[i - 1] if i > 0 else None
            nxt = toks[i + 1] if i + 1 < len(toks) else None
            if ch == "ﾞ" and items and not (style == "mesa" and prev == "て"):
                cursor -= 1
            elif i > 0:
                is_h = ch in ("♡", "♥", "❤")
                prev_h = prev in ("♡", "♥", "❤")
                if (is_h and prev != " ") or (prev_h and ch != " "):
                    cursor += 1
            w, rows = self.glyph(ch, style=style, prev=prev, nxt=nxt)
            items.append((ch, w, rows, cursor))
            cursor += w + 1
        return (items, max(1, cursor - 1))

    @staticmethod
    def active_col_span(items: List[Tuple[str, int, List[int], int]]) -> Tuple[int, int]:
        min_c, max_c = 10**9, -1
        for _, w, rows, col_off in items:
            for r in rows:
                for c in range(w):
                    if (r & (1 << (w - 1 - c))) != 0:
                        min_c = min(min_c, col_off + c)
                        max_c = max(max_c, col_off + c + 1)
        if max_c < 0:
            return (0, 1)
        return (min_c, max_c)


def draw_emitter_aa(
    canvas: Image.Image,
    cx: float,
    cy: float,
    pitch_y: float,
    style: str,
    color: Tuple[int, int, int],
    hole_color: Tuple[int, int, int] = C_PAPER,
) -> None:
    """4x supersampled single emitter stamped onto canvas cleanly."""
    ss = 4
    pad = int(np.ceil(pitch_y * 0.6)) + 2
    bx0 = int(np.floor(cx - pad))
    by0 = int(np.floor(cy - pad))
    bw = pad * 2
    bh = pad * 2
    sub = canvas.crop((bx0, by0, bx0 + bw, by0 + bh)).resize((bw * ss, bh * ss), Image.NEAREST)
    d = ImageDraw.Draw(sub)
    lcx = (cx - bx0) * ss
    lcy = (cy - by0) * ss
    py = pitch_y * ss
    if style == "mesa":
        half = py * 0.395
        cr = max(1.0, py * 0.020)
        d.rounded_rectangle([lcx - half, lcy - half, lcx + half, lcy + half], radius=cr, fill=color)
        hr = py * 0.175
        d.ellipse([lcx - hr, lcy - hr, lcx + hr, lcy + hr], fill=hole_color)
    else:
        r = py * 0.405
        d.ellipse([lcx - r, lcy - r, lcx + r, lcy + r], fill=color)
    sub_down = sub.resize((bw, bh), Image.Resampling.LANCZOS)
    canvas.paste(sub_down, (bx0, by0))


def render_glyph_block(
    w_cols: int,
    rows: List[int],
    pitch_y: float,
    col_aspect: float,
    style: str,
    bg_color: Tuple[int, int, int],
    fg_color: Tuple[int, int, int],
    hole_color: Tuple[int, int, int],
    show_pins: bool = True,
    pin_color: Tuple[int, int, int] = C_PIN_OFF,
) -> Image.Image:
    ss = 4
    pitch_x = pitch_y * col_aspect
    out_w = max(1, int(round(w_cols * pitch_x)))
    out_h = max(1, int(round(7.0 * pitch_y)))
    img = Image.new("RGB", (out_w * ss, out_h * ss), bg_color)
    d = ImageDraw.Draw(img)
    py = pitch_y * ss
    px = pitch_x * ss
    pin_r = max(2.0, py * 0.085)
    for r_idx in range(7):
        cy = (r_idx + 0.5) * py
        row_bits = rows[r_idx]
        for c_idx in range(w_cols):
            cx = (c_idx + 0.5) * px
            if (row_bits & (1 << (w_cols - 1 - c_idx))) != 0:
                if style == "mesa":
                    half = py * 0.395
                    cr = max(1.0, py * 0.020)
                    d.rounded_rectangle([cx - half, cy - half, cx + half, cy + half], radius=cr, fill=fg_color)
                    hr = py * 0.175
                    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=hole_color)
                else:
                    r = py * 0.405
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fg_color)
            elif show_pins:
                d.ellipse([cx - pin_r, cy - pin_r, cx + pin_r, cy + pin_r], fill=pin_color)
    return img.resize((out_w, out_h), Image.Resampling.LANCZOS)


def render_imprint_band(
    rom_lookup: ROMLookup,
    text: str,
    style: str,
    pitch_y: float,
    is_date: bool,
    trim_leading_apos: bool,
    bg_color: Tuple[int, int, int],
    fg_color: Tuple[int, int, int],
    hole_color: Tuple[int, int, int],
) -> Tuple[Image.Image, float]:
    """Renders full LED sentence strip via 4x SS. Returns (Image, offset_to_leftmost_lit_px)."""
    aspect = 1.06 if style == "mesa" else 1.10
    items, total_cols = rom_lookup.layout(text, style=style, is_date=is_date)
    c0_lit, c1_lit = rom_lookup.active_col_span(items)
    if trim_leading_apos and items and items[0][0] == "'":
        start_col = 3
    else:
        start_col = 0
    vis_cols = max(1, total_cols - start_col)

    ss = 4
    py = pitch_y * ss
    px = pitch_y * aspect * ss
    pad_ss = int(round(0.25 * py))
    out_w = int(np.ceil(vis_cols * pitch_y * aspect)) + 4
    out_h = int(np.ceil(7.0 * pitch_y)) + 4
    img = Image.new("RGB", (out_w * ss, out_h * ss), bg_color)
    d = ImageDraw.Draw(img)

    for _, gw, grows, col_off in items:
        for r_idx in range(7):
            cy = (r_idx + 0.5) * py + pad_ss
            rb = grows[r_idx]
            for c_idx in range(gw):
                if (rb & (1 << (gw - 1 - c_idx))) != 0:
                    cx = ((col_off + c_idx - start_col) + 0.5) * px + pad_ss
                    if cx < 0:
                        continue
                    if style == "mesa":
                        half = py * 0.395
                        cr = max(1.0, py * 0.020)
                        d.rounded_rectangle([cx - half, cy - half, cx + half, cy + half], radius=cr, fill=fg_color)
                        hr = py * 0.175
                        d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=hole_color)
                    else:
                        r = py * 0.405
                        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fg_color)

    lit_left_out = (c0_lit - start_col) * pitch_y * aspect + (pad_ss / ss)
    return img.resize((out_w, out_h), Image.Resampling.LANCZOS), lit_left_out


def draw_rule(d: ImageDraw.ImageDraw, x0: float, x1: float, y: float, w: int, color: Tuple[int, int, int]) -> None:
    d.line([(x0, y), (x1, y)], fill=color, width=w)


def draw_masthead(
    canvas: Image.Image,
    d: ImageDraw.ImageDraw,
    fonts: FontSet,
    subtitle: str,
    meta_right: str,
    margin_l: int,
    right_edge: int,
    emitter_style: str = "mesa",
) -> None:
    top_y = 138
    draw_bi(d, fonts, "rxnGlyph", margin_l, top_y, 52, 700, C_INK)
    draw_bi(d, fonts, subtitle, margin_l, top_y + 62, 24, 400, C_MUTED, cjk_kind="sc")
    draw_bi(d, fonts, meta_right, right_edge - 52, top_y + 18, 22, 600, C_INK, align_right=True, cjk_kind="sc")
    draw_emitter_aa(canvas, right_edge - 18, top_y + 30, 38.0, emitter_style, C_VERMILION, hole_color=C_PAPER)


def draw_footer(
    d: ImageDraw.ImageDraw,
    fonts: FontSet,
    page_h: int,
    margin_l: int,
    right_edge: int,
    folio: str,
) -> None:
    foot_y = page_h - 130
    draw_rule(d, margin_l, right_edge, foot_y - 28, 1, C_RULE_SUB)
    draw_bi(d, fonts, "Runze Ni · SpektraCam", margin_l, foot_y, 20, 400, C_MUTED)
    draw_bi(d, fonts, folio, right_edge, foot_y, 20, 600, C_INK, align_right=True)


# ---------------------------------------------------------------------------
# Plate 1.0: Specimen + Divergent Variants + Bilingual Demo
# ---------------------------------------------------------------------------
def build_plate_specimen(rom_lookup: ROMLookup, fonts: FontSet, out_path: Path) -> None:
    W, H = 2400, 3120
    margin_l, sub_x, col2_x, right_e = 160, 430, 720, 2240
    field_w = right_e - col2_x  # 1520 px

    im = Image.new("RGB", (W, H), C_PAPER)
    d = ImageDraw.Draw(im)
    draw_masthead(im, d, fonts, "字样 · Specimen", "MIT · SIL OFL 1.1", margin_l, right_e, emitter_style="mesa")

    # 1. Grid (1-7 x 7)
    sec1_rule = 290
    draw_rule(d, margin_l, right_e, sec1_rule, 2, C_RULE_PRI)
    y1 = sec1_rule + 36
    draw_bi(d, fonts, "网格 · Grid", margin_l, y1, 22, 700, C_INK, cjk_kind="sc")
    draw_bi(d, fonts, "1–7 × 7", sub_x, y1 + 2, 20, 400, C_MUTED)

    gcols, grows = 49, 11
    gpitch = field_w / gcols
    gh = grows * gpitch
    for c in range(gcols + 1):
        gx = col2_x + c * gpitch
        d.line([(gx, y1), (gx, y1 + gh)], fill=C_V_GRID, width=1)
    for r in range(grows + 1):
        gy = y1 + r * gpitch
        d.line([(col2_x, gy), (right_e, gy)], fill=C_V_GRID, width=1)
    d.rectangle([col2_x, y1, right_e, y1 + gh], outline=C_V_BORDER, width=2)

    hero_y = y1 + 2.0 * gpitch
    for ch, sc in [("年", 3), ("月", 10), ("は", 17), ("チ", 25), ("お", 33), ("♥", 40)]:
        gw, gbits = rom_lookup.glyph(ch, style="mesa")
        cell_img = render_glyph_block(
            gw, gbits, gpitch, 1.0, "mesa",
            bg_color=C_PAPER, fg_color=C_INK, hole_color=C_PAPER, show_pins=False,
        )
        # Paste active dots cleanly onto grid lines by keeping grid lines where cell_img==C_PAPER
        hx = int(round(col2_x + sc * gpitch))
        hy = int(round(hero_y))
        arr_bg = np.asarray(im.crop((hx, hy, hx + cell_img.width, hy + cell_img.height))).copy()
        arr_fg = np.asarray(cell_img)
        fg_mask = np.any(np.abs(arr_fg.astype(int) - np.array(C_PAPER)) > 8, axis=2)
        arr_bg[fg_mask] = arr_fg[fg_mask]
        im.paste(Image.fromarray(arr_bg), (hx, hy))

    # 2. Glyphs
    sec2_rule = int(round(y1 + gh + 44))
    draw_rule(d, margin_l, right_e, sec2_rule, 2, C_RULE_PRI)
    sp_py = 13.5
    sp_asp = 1.06
    sp_px = sp_py * sp_asp
    sp_gh = int(round(7.0 * sp_py))  # 95 px
    row_gap = 28
    latin_step = (field_w - 5.0 * sp_px) / 12.0

    y_lat = sec2_rule + 36
    draw_bi(d, fonts, "字符 · Glyphs", margin_l, y_lat, 22, 700, C_INK, cjk_kind="sc")
    draw_bi(d, fonts, "拉丁 · Latin", sub_x, y_lat + 2, 20, 400, C_MUTED, cjk_kind="sc")

    def paste_glyph_row(chars: List[str], start_y: int, step_x: Optional[float] = None, gap_x: float = 42.0) -> None:
        cx = float(col2_x)
        for idx, ch in enumerate(chars):
            gw, gbits = rom_lookup.glyph(ch, style="mesa")
            gimg = render_glyph_block(gw, gbits, sp_py, sp_asp, "mesa", C_PAPER, C_INK, C_PAPER, show_pins=True)
            px = int(round(col2_x + idx * step_x)) if step_x is not None else int(round(cx))
            im.paste(gimg, (px, start_y))
            cx += gimg.width + gap_x

    paste_glyph_row(list("ABCDEFGHIJKLM"), y_lat, step_x=latin_step)
    y_lat2 = y_lat + sp_gh + row_gap
    paste_glyph_row(list("NOPQRSTUVWXYZ"), y_lat2, step_x=latin_step)
    y_lat3 = y_lat2 + sp_gh + row_gap
    paste_glyph_row(["Ä", "Ö", "Ü", "Ñ", "Œ"], y_lat3, step_x=latin_step)

    # Numerals
    r_num = y_lat3 + sp_gh + 32
    draw_rule(d, sub_x, right_e, r_num, 1, C_RULE_SUB)
    y_num = r_num + 30
    draw_bi(d, fonts, "数字 · Numerals", sub_x, y_num + 2, 20, 400, C_MUTED, cjk_kind="sc")
    paste_glyph_row(list("0123456789"), y_num, step_x=latin_step)

    # Symbols
    r_sym = y_num + sp_gh + 32
    draw_rule(d, sub_x, right_e, r_sym, 1, C_RULE_SUB)
    y_sym1 = r_sym + 30
    draw_bi(d, fonts, "符号 · Symbols", sub_x, y_sym1 + 2, 20, 400, C_MUTED, cjk_kind="sc")
    paste_glyph_row(["'", "\"", "!", "‼", "¡", "?", ".", ",", ":", "-", "_", "="], y_sym1, gap_x=44.0)
    y_sym2 = y_sym1 + sp_gh + row_gap
    paste_glyph_row(["(", ")", "/", "+", "±", "°", "&", "%", "*", "♡", "♥"], y_sym2, gap_x=44.0)

    # CJK (Kanji + Kana)
    r_cjk = y_sym2 + sp_gh + 32
    draw_rule(d, sub_x, right_e, r_cjk, 1, C_RULE_SUB)
    y_cjk1 = r_cjk + 30
    draw_bi(d, fonts, "日文 · CJK", sub_x, y_cjk1 + 2, 20, 400, C_MUTED, cjk_kind="sc")
    paste_glyph_row(["年", "月", "日", "か", "わ", "い", "は", "チ", "ー", "ス", "ﾞ"], y_cjk1, gap_x=38.0)
    y_cjk2 = y_cjk1 + sp_gh + row_gap
    paste_glyph_row(["お", "め", "て", "と", "う", "・"], y_cjk2, gap_x=44.0)

    # 3. Variants (A, Y, !, ﾞ)
    sec3_rule = y_cjk2 + sp_gh + 44
    draw_rule(d, margin_l, right_e, sec3_rule, 2, C_RULE_PRI)
    y_var = sec3_rule + 36
    draw_bi(d, fonts, "差异 · Variants", margin_l, y_var, 22, 700, C_INK, cjk_kind="sc")
    draw_bi(d, fonts, "Mesa / Dot", sub_x, y_var + 2, 20, 400, C_MUTED)

    var_chars = [("A", "A"), ("Y", "Y"), ("!", "!"), ("ﾞ", "゛")]
    slot_w = field_w / 4.0  # 380 px
    v_py = 13.0
    for idx, (ch_key, ch_disp) in enumerate(var_chars):
        sx = int(round(col2_x + idx * slot_w))
        draw_bi(d, fonts, ch_disp, sx, y_var + 30, 28, 700, C_INK, cjk_kind="jp")
        mw, mrows = rom_lookup.glyph(ch_key, style="mesa")
        dw, drows = rom_lookup.glyph(ch_key, style="dot")
        mimg = render_glyph_block(mw, mrows, v_py, 1.06, "mesa", C_PAPER, C_INK, C_PAPER, show_pins=True)
        dimg = render_glyph_block(dw, drows, v_py, 1.10, "dot", C_PAPER, C_INK, C_PAPER, show_pins=True)
        im.paste(mimg, (sx + 48, y_var))
        im.paste(dimg, (sx + 48 + mimg.width + 26, y_var))

    # 4. Demo (Mesa 1.06 & Dot 1.10)
    sec4_rule = y_var + int(round(7 * v_py)) + 44
    draw_rule(d, margin_l, right_e, sec4_rule, 2, C_RULE_PRI)
    imp_py = 13.5

    y_mesa = sec4_rule + 36
    draw_bi(d, fonts, "方晶 · Mesa", margin_l, y_mesa, 22, 700, C_INK, cjk_kind="sc")
    draw_bi(d, fonts, "1.06", sub_x, y_mesa + 2, 20, 400, C_MUTED)
    m_date, _ = render_imprint_band(rom_lookup, " '94 10 25", "mesa", imp_py, True, True, C_PAPER, C_VERMILION, C_PAPER)
    im.paste(m_date, (col2_x, y_mesa))
    y_mesa2 = y_mesa + m_date.height + 28
    m_cap, _ = render_imprint_band(rom_lookup, "はい!! チーズ", "mesa", imp_py, False, False, C_PAPER, C_INK, C_PAPER)
    im.paste(m_cap, (col2_x, y_mesa2))

    r_dot = y_mesa2 + m_cap.height + 36
    draw_rule(d, margin_l, right_e, r_dot, 1, C_RULE_SUB)
    y_dot = r_dot + 36
    draw_bi(d, fonts, "圆点 · Dot", margin_l, y_dot, 22, 700, C_INK, cjk_kind="sc")
    draw_bi(d, fonts, "1.10", sub_x, y_dot + 2, 20, 400, C_MUTED)
    d_date, _ = render_imprint_band(rom_lookup, " '21年 6月 4日", "dot", imp_py, True, True, C_PAPER, C_VERMILION, C_PAPER)
    im.paste(d_date, (col2_x, y_dot))
    y_dot2 = y_dot + d_date.height + 28
    d_cap1, _ = render_imprint_band(rom_lookup, "♥お・め・で・と・う♥", "dot", imp_py, False, False, C_PAPER, C_INK, C_PAPER)
    im.paste(d_cap1, (col2_x, y_dot2))
    y_dot3 = y_dot2 + d_cap1.height + 28
    d_cap2, _ = render_imprint_band(rom_lookup, "♥ JE T'AIME ♥", "dot", imp_py, False, False, C_PAPER, C_INK, C_PAPER)
    im.paste(d_cap2, (col2_x, y_dot3))

    draw_footer(d, fonts, H, margin_l, right_e, "1.0")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)
    print(f"Wrote {out_path} (last demo Y={y_dot3 + d_cap2.height}, foot rule={H - 158})")


# ---------------------------------------------------------------------------
# Plate 2.0: Real Sentences 35mm Emulsion vs. ROM
# ---------------------------------------------------------------------------
def build_plate_sentences(rom_lookup: ROMLookup, fonts: FontSet, ref_dir: Path, audit_dir: Path, out_path: Path) -> None:
    W, H = 2400, 3260
    margin_l, sub_x, col2_x, right_e = 160, 430, 620, 2240

    im = Image.new("RGB", (W, H), C_PAPER)
    d = ImageDraw.Draw(im)
    draw_masthead(im, d, fonts, "整句对比 · Sentences", "35mm / ROM", margin_l, right_e, emitter_style="mesa")

    # (style, text, is_date, trim_apos, image_path, tight_ink_bbox_x0_y0_x1_y1)
    strips = [
        ("mesa", "'22年 3月29日", True, True, audit_dir / "crop_11a_gen3_s2-pano-xl_01_L.png", (72, 67, 404, 106)),
        ("mesa", "はい!! チーズ", False, False, ref_dir / "gen2/autoboy-s2_02_haicheese_flickr.jpg", (700, 596, 840, 619)),
        ("mesa", "かわいい !!", False, False, audit_dir / "crop_04_gen2_autoboy-sii-pano_01.png", (161, 33, 386, 86)),
        ("mesa", "♡ I ♥ YOU ♡", False, False, audit_dir / "crop_06_gen2_new-autoboy-zoom_01.png", (119, 28, 520, 78)),
        ("mesa", "HAPPY NEW YEAR!", False, False, audit_dir / "crop_17_gen3_canon-autoboy-jet_01.png", (223, 22, 886, 70)),
        ("dot", "'21年 6月 4日", True, True, audit_dir / "crop_08_gen3_autoboy-luna-35_01.png", (238, 49, 576, 95)),
        ("dot", "♥お・め・で・と・う♥", False, False, ref_dir / "gen3/autoboylunaxl_omedetou_hires_lomo.jpg", (1652, 1432, 2160, 1477)),
        ("dot", "DANKE SCHÖN!", False, False, ref_dir / "gen3/autoboy-luna_danke-schoen_flickr.jpg", (719, 594, 909, 613)),
        ("dot", "ICH LIEBE DICH♥", False, False, ref_dir / "gen3/autoboy-luna_ich-liebe-dich_hires_lomo.jpg", (1092, 977, 1523, 1008)),
        ("dot", "♥ JE T'AIME ♥", False, False, audit_dir / "crop_14_gen3_autoboyluna_01.png", (268, 58, 666, 94)),
    ]

    py_rom = 11.8
    pad_out_x = 18.0
    pad_out_y = 13.0
    plate_idx = 1

    def render_group(label_zh: str, spec_str: str, items_group, start_rule_y: int) -> int:
        nonlocal plate_idx
        draw_rule(d, margin_l, right_e, start_rule_y, 2, C_RULE_PRI)
        cur_y = start_rule_y + 28
        draw_bi(d, fonts, label_zh, margin_l, cur_y, 22, 700, C_INK, cjk_kind="sc")
        draw_bi(d, fonts, spec_str, margin_l, cur_y + 30, 20, 400, C_MUTED)

        for idx, (style, text, is_date, trim_apos, img_path, (ix0, iy0, ix1, iy1)) in enumerate(items_group):
            if idx > 0:
                draw_rule(d, sub_x, right_e, cur_y, 1, C_RULE_SUB)
                cur_y += 22
            draw_bi(d, fonts, f"{plate_idx:02d}", sub_x, cur_y + 2, 20, 400, C_MUTED)
            plate_idx += 1

            aspect = 1.06 if style == "mesa" else 1.10
            px_rom = py_rom * aspect
            layout_items, _ = rom_lookup.layout(text, style=style, is_date=is_date)
            c0_lit, c1_lit = rom_lookup.active_col_span(layout_items)
            active_cols = c1_lit - c0_lit
            target_active_w = active_cols * px_rom

            src_im = Image.open(img_path).convert("RGB")
            ink_w = max(1.0, float(ix1 - ix0))
            # Strictly isotropic scaling locked to measured horizontal ink span
            scale = target_active_w / ink_w
            src_pad_x = pad_out_x / scale
            src_pad_y = pad_out_y / scale
            # Cap vertical height so tilted scan strips stay compact (~1.35x glyphH max)
            max_src_h = (7.0 * py_rom * 1.32 + 2.0 * pad_out_y) / scale
            cy_mid = 0.5 * (iy0 + iy1)
            half_src_h = min(0.5 * (iy1 - iy0) + src_pad_y, 0.5 * max_src_h)

            cx0 = max(0, int(np.floor(ix0 - src_pad_x)))
            cy0 = max(0, int(np.floor(cy_mid - half_src_h)))
            cx1 = min(src_im.width, int(np.ceil(ix1 + src_pad_x)))
            cy1 = min(src_im.height, int(np.ceil(cy_mid + half_src_h)))
            crop = src_im.crop((cx0, cy0, cx1, cy1))

            draw_w = int(round(crop.width * scale))
            draw_h = int(round(crop.height * scale))
            resized = crop.resize((draw_w, draw_h), Image.Resampling.LANCZOS)
            im.paste(resized, (col2_x, cur_y))
            d.rectangle([col2_x, cur_y, col2_x + draw_w - 1, cur_y + draw_h - 1], outline=C_CROP_BORDER, width=1)

            datum_x = col2_x + (ix0 - cx0) * scale
            datum_rx = col2_x + (ix1 - cx0) * scale
            tick_y0 = cur_y + draw_h + 4
            tick_y1 = tick_y0 + 10
            d.line([(datum_x, tick_y0), (datum_x, tick_y1)], fill=C_VERMILION, width=2)
            d.line([(datum_rx, tick_y0), (datum_rx, tick_y1)], fill=C_VERMILION, width=2)

            rom_img, lit_left_out = render_imprint_band(
                rom_lookup, text, style=style, pitch_y=py_rom,
                is_date=is_date, trim_leading_apos=trim_apos,
                bg_color=C_PAPER, fg_color=C_INK, hole_color=C_PAPER,
            )
            rom_x = int(round(datum_x - lit_left_out))
            rom_y = tick_y1 + 4
            im.paste(rom_img, (rom_x, rom_y))
            cur_y = rom_y + rom_img.height + 22

        return cur_y

    after_mesa = render_group("方晶 · Mesa", "1.06", strips[:5], 282)
    after_dot = render_group("圆点 · Dot", "1.10", strips[5:], after_mesa + 10)
    draw_footer(d, fonts, H, margin_l, right_e, "2.0")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)
    print(f"Wrote {out_path} (after_dot={after_dot}, foot_rule={H - 158})")


# ---------------------------------------------------------------------------
# Plates 3.0 & 4.0: All Verified Characters (48 Mesa / 49 Dot)
# ---------------------------------------------------------------------------
def build_plate_characters(
    rom_lookup: ROMLookup,
    fonts: FontSet,
    manifest_items: List[dict],
    crops_dir: Path,
    style: str,
    folio: str,
    out_path: Path,
) -> None:
    W = 2400
    margin_l, col2_x, right_e = 160, 460, 2240
    field_w = right_e - col2_x  # 1780 px

    cols_per_row = 6
    card_gap = 16
    card_w = (field_w - (cols_per_row - 1) * card_gap) // cols_per_row  # 283 px
    tile_px = 124
    tile_gap = 7
    inner_x = (card_w - (tile_px * 2 + tile_gap)) // 2
    hdr_h = 44
    card_h = hdr_h + tile_px + 14  # 182 px
    row_gap = 16

    groups = [
        ("数字 · Numerals", set("0123456789")),
        ("拉丁 · Latin", set("ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜÑŒ")),
        ("日文 · CJK", set("年月日かわいはチースﾞおめてとう・")),
        ("符号 · Symbols", set("♡♥'\"!‼")),
    ]

    by_char = {item["char"]: item for item in manifest_items}
    grouped: List[Tuple[str, List[dict]]] = []
    for title, ch_set in groups:
        items = [item for item in manifest_items if item["char"] in ch_set]
        if items:
            grouped.append((title, items))

    # Measure total height dynamically, keeping vertical plate proportion >= 2560
    cur_y = 286
    for g_idx, (_, items) in enumerate(grouped):
        nrows = (len(items) + cols_per_row - 1) // cols_per_row
        cur_y += 30 + nrows * card_h + max(0, nrows - 1) * row_gap + 36
    H = max(2560, cur_y + 180)

    im = Image.new("RGB", (W, H), C_PAPER)
    d = ImageDraw.Draw(im)
    title_sub = "单字对比 · Mesa" if style == "mesa" else "单字对比 · Dot"
    meta_r = f"{len(manifest_items)} 实拍 / ROM"
    draw_masthead(im, d, fonts, title_sub, meta_r, margin_l, right_e, emitter_style=style)

    led_fg = C_MESA_LED if style == "mesa" else C_DOT_LED
    col_aspect = 1.06 if style == "mesa" else 1.10

    cur_y = 286
    for g_idx, (sec_title, items) in enumerate(grouped):
        draw_rule(d, margin_l, right_e, cur_y, 2 if g_idx == 0 else 1, C_RULE_PRI if g_idx == 0 else C_RULE_SUB)
        cur_y += 30
        draw_bi(d, fonts, sec_title, margin_l, cur_y + 2, 22, 700, C_INK, cjk_kind="sc")

        for idx, item in enumerate(items):
            r, c = divmod(idx, cols_per_row)
            cx = col2_x + c * (card_w + card_gap)
            cy = cur_y + r * (card_h + row_gap)

            # Card outline (hairline, crisp Swiss specification)
            d.rectangle([cx, cy, cx + card_w - 1, cy + card_h - 1], fill=C_PAPER, outline=C_RULE_SUB, width=1)

            ch = item["char"]
            disp = "゛" if ch == "ﾞ" else ("!!" if ch == "‼" else ch)
            draw_bi(d, fonts, disp, cx + inner_x, cy + 7, 30, 700, C_INK, cjk_kind="jp")

            # Film crop tile (left)
            crop_im = Image.open(crops_dir / item["file"]).convert("RGB")
            cw_s, ch_s = crop_im.size
            side = max(cw_s, ch_s)
            sq = Image.new("RGB", (side, side), C_FILM_BG)
            sq.paste(crop_im, ((side - cw_s) // 2, (side - ch_s) // 2))
            film_tile = sq.resize((tile_px, tile_px), Image.Resampling.LANCZOS)
            tx1 = cx + inner_x
            ty = cy + hdr_h
            im.paste(film_tile, (tx1, ty))
            d.rectangle([tx1, ty, tx1 + tile_px - 1, ty + tile_px - 1], outline=C_CROP_BORDER, width=1)

            # ROM tile (right, 4x SS on C_FILM_BG)
            gw, grows = rom_lookup.glyph(ch, style=style)
            span_c = max(7.2, gw + 2.6)
            span_r = 9.4
            py_tile = min(tile_px / (span_c * col_aspect), tile_px / span_r)
            px_tile = py_tile * col_aspect
            rom_block = render_glyph_block(
                gw, grows, py_tile, col_aspect, style,
                bg_color=C_FILM_BG, fg_color=led_fg, hole_color=C_MESA_HOLE,
                show_pins=True, pin_color=C_FILM_OFF,
            )
            rom_tile = Image.new("RGB", (tile_px, tile_px), C_FILM_BG)
            ox = int(round((tile_px - gw * px_tile) * 0.5))
            oy = int(round((tile_px - 7.0 * py_tile) * 0.5))
            rom_tile.paste(rom_block, (ox, oy))
            tx2 = tx1 + tile_px + tile_gap
            im.paste(rom_tile, (tx2, ty))
            d.rectangle([tx2, ty, tx2 + tile_px - 1, ty + tile_px - 1], outline=C_CROP_BORDER, width=1)

        nrows = (len(items) + cols_per_row - 1) // cols_per_row
        cur_y += nrows * card_h + max(0, nrows - 1) * row_gap + 36

    draw_footer(d, fonts, H, margin_l, right_e, folio)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)
    print(f"Wrote {out_path} ({W}x{H}, {len(manifest_items)} chars)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    parser.add_argument("--fonts-dir", type=Path, required=True)
    parser.add_argument("--reference-dir", type=Path, default=None)
    parser.add_argument("--audit-dir", type=Path, default=None)
    parser.add_argument("--preview-dir", type=Path, default=None)
    args = parser.parse_args()

    rom_lookup = ROMLookup(load_rom(args.rom))
    fonts = FontSet(args.fonts_dir)
    spec_dir = ROOT / "specimen"
    spec_dir.mkdir(parents=True, exist_ok=True)

    p1 = spec_dir / "rxnglyph_specimen.png"
    build_plate_specimen(rom_lookup, fonts, p1)
    rendered = [p1]

    if args.reference_dir is not None and args.audit_dir is not None:
        p2 = spec_dir / "rxnglyph_sentences.png"
        p3 = spec_dir / "rxnglyph_characters_mesa.png"
        p4 = spec_dir / "rxnglyph_characters_dot.png"
        build_plate_sentences(rom_lookup, fonts, args.reference_dir, args.audit_dir, p2)
        manifest = json.loads((args.audit_dir / "glyph_crops" / "manifest.json").read_text(encoding="utf-8"))
        build_plate_characters(rom_lookup, fonts, manifest["gen2"], args.audit_dir / "glyph_crops" / "gen2", "mesa", "3.0", p3)
        build_plate_characters(rom_lookup, fonts, manifest["gen3"], args.audit_dir / "glyph_crops" / "gen3", "dot", "4.0", p4)
        rendered.extend([p2, p3, p4])

    if args.preview_dir is not None:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        for p in rendered:
            src = Image.open(p)
            for pw in (830, 390):
                ph = int(round(src.height * (pw / src.width)))
                src.resize((pw, ph), Image.Resampling.LANCZOS).save(args.preview_dir / f"{p.stem}_{pw}px.png")
        print(f"Saved downscaled previews to {args.preview_dir}")


if __name__ == "__main__":
    main()
