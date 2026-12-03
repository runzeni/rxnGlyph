# rxnGlyph

7 行线扫 LED 点阵字体与字符 ROM（`1–7 × 7`），还原 35mm 胶片石英日期后背印刻，为 [SpektraCam](https://github.com/runzeni/SpektraCam) 构建。

A 7-row line-scan LED matrix typeface and character ROM (`1–7 × 7`) modeled after 35mm quartz date-back imprints, built for [SpektraCam](https://github.com/runzeni/SpektraCam).

![rxnGlyph Specimen](specimen/rxnglyph_specimen.png)

## 实拍对比 / Film vs. ROM

![Sentences Comparison](specimen/rxnglyph_sentences.png)

![Mesa Characters Comparison](specimen/rxnglyph_characters_mesa.png)

![Dot Characters Comparison](specimen/rxnglyph_characters_dot.png)

## 款式 / Styles

| 字体 / Style | 纵横比 / Aspect | 发光单元 / Emitter | ROM 差异 / Overrides |
| --- | --- | --- | --- |
| `rxnGlyph Mesa` | `1.06` | 方晶带孔 / Square planar die + bond pad | Gen 2 (`A`, `Y`, `!`, `ﾞ`) |
| `rxnGlyph Dot` | `1.10` | 圆点 / Circular emitter | Gen 3 (`A`, `Y`, `!`, `ﾞ`) |

## 目录 / Files

| 路径 / Path | 说明 / Description |
| --- | --- |
| [`fonts/otf/`](fonts/otf/) | OpenType (`rxnGlyphMesa-Regular.otf`, `rxnGlyphDot-Regular.otf`) |
| [`fonts/ttf/`](fonts/ttf/) | TrueType (`rxnGlyphMesa-Regular.ttf`, `rxnGlyphDot-Regular.ttf`) |
| [`fonts/woff2/`](fonts/woff2/) | WebFont (`rxnGlyphMesa-Regular.woff2`, `rxnGlyphDot-Regular.woff2`) |
| [`data/rxnglyph_rom.json`](data/rxnglyph_rom.json) | 字符 ROM 与差异矩阵 / Character ROM & override specification |
| [`Sources/rxnGlyph/`](Sources/rxnGlyph/) | Swift Package (`RxnGlyph.swift`) |
| [`scripts/`](scripts/) | 字体构建与图版脚本 / Font compiler & plate renderer |

## 使用 / Usage

```css
@font-face {
  font-family: "rxnGlyph Mesa";
  src: url("fonts/woff2/rxnGlyphMesa-Regular.woff2") format("woff2");
}
```

```swift
.package(url: "https://github.com/runzeni/rxnGlyph.git", from: "1.0.0")
```

```bash
uv run --with fonttools --with brotli python3 scripts/build_fonts.py
swift test
```

## 许可 / License

- 代码与 ROM 数据（`RxnGlyph.swift`、`rxnglyph_rom.json`、`scripts/`）：[MIT](LICENSE)
- 字体文件（`.otf`、`.ttf`、`.woff2`）：[SIL OFL 1.1](OFL.txt)

Code and ROM data: [MIT](LICENSE) · Compiled fonts: [SIL OFL 1.1](OFL.txt)
