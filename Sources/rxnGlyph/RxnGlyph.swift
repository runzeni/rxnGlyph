import Foundation

/// `rxnGlyph` — 7-row vertical line-scan LED matrix character ROM (`1–7 × 7`).
///
/// Uses a shared base ROM with sparse per-generation overrides (`overriddenCharacters`:
/// `"A"`, `"Y"`, `"!"`, `"ﾞ"`) separating Canon's two physical LED matrix generations:
/// - **Mesa** (`.mesa`, `colAspect = 1.06`): `1 : 1` square planar GaAsP/GaP LED die
///   (`halfX = halfY = 0.395p`, `cornerR = 0.020p`) with a central circular wire-bond
///   contact pad (`holeR = 0.175p`).
/// - **Dot** (`.dot`, `colAspect = 1.10`): Compact circular emitter (`r = 0.405p`).
public enum RxnGlyph {
    public struct GlyphDef: Equatable, Sendable {
        public let width: Int
        public let rows: [UInt8]

        public init(_ width: Int, _ rows: [UInt8]) {
            self.width = width
            self.rows = rows
        }

        /// Returns `true` if the emitter at `(col, row)` (`0..<width`, `0..<7` top-to-bottom) is active.
        public func isOn(col: Int, row: Int) -> Bool {
            guard col >= 0, col < width, row >= 0, row < rows.count else { return false }
            return (rows[row] & UInt8(1 << (width - 1 - col))) != 0
        }
    }

    public enum Style: String, CaseIterable, Sendable {
        case mesa
        case dot

        public var colAspect: Double {
            switch self {
            case .mesa: 1.06
            case .dot: 1.10
            }
        }
    }

    /// Characters with verified Mesa vs. Dot hardware bitmap or slot-width divergences.
    public static let overriddenCharacters: Set<Character> = ["A", "Y", "!", "ﾞ"]

    /// Expands multi-character hardware sequences (`!!` -> `‼`, `" !!"` -> `"!"` on `.dot` or `"‼"` on `.mesa`,
    /// `ズ` -> `ス` + `ﾞ`, `で` -> `て` + `ﾞ`, and `" '"` in formatted dates).
    public static func expandTokens(
        _ text: String,
        isDateFormat: Bool = false,
        style: Style = .mesa
    ) -> [Character] {
        let chars = Array(text)
        var out: [Character] = []
        out.reserveCapacity(chars.count + 4)
        var i = 0
        while i < chars.count {
            if i + 2 < chars.count && chars[i] == " " && chars[i + 1] == "!" && chars[i + 2] == "!" {
                out.append(style == .dot ? "!" : "‼")
                i += 3
                continue
            }
            if i + 1 < chars.count && chars[i] == "!" && chars[i + 1] == "!" {
                out.append("‼")
                i += 2
                continue
            }
            if isDateFormat && i + 1 < chars.count && chars[i] == " " && chars[i + 1] == "'" {
                out.append("'")
                i += 2
                continue
            }
            switch chars[i] {
            case "ズ":
                out.append("ス")
                out.append("ﾞ")
            case "で":
                out.append("て")
                out.append("ﾞ")
            default:
                out.append(chars[i])
            }
            i += 1
        }
        return out
    }

    private static func styleOverride(
        for char: Character,
        style: Style,
        compactApostrophe: Bool
    ) -> GlyphDef? {
        switch char {
        case "!":
            guard !compactApostrophe else { return nil }
            switch style {
            case .mesa:
                return GlyphDef(3, [0x02, 0x02, 0x02, 0x02, 0x02, 0x00, 0x02])
            case .dot:
                return GlyphDef(4, [0x03, 0x03, 0x03, 0x03, 0x03, 0x00, 0x03])
            }
        case "ﾞ", "゛":
            switch style {
            case .mesa:
                return GlyphDef(3, [0x05, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00])
            case .dot:
                return GlyphDef(3, [0x02, 0x05, 0x02, 0x00, 0x00, 0x00, 0x00])
            }
        default:
            break
        }

        switch char.uppercased().first ?? char {
        case "A":
            switch style {
            case .mesa:
                return GlyphDef(5, [0x0E, 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11])
            case .dot:
                return GlyphDef(5, [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11])
            }
        case "Y":
            switch style {
            case .mesa:
                return GlyphDef(5, [0x11, 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04])
            case .dot:
                return GlyphDef(5, [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04])
            }
        default:
            return nil
        }
    }

    /// Looks up the `1–7 × 7` bitmap definition for a single character.
    public static func glyph(
        for char: Character,
        style: Style = .mesa,
        previous: Character? = nil,
        next: Character? = nil,
        compactApostrophe: Bool = false
    ) -> GlyphDef {
        if char == " " {
            if compactApostrophe {
                return GlyphDef(3, [0, 0, 0, 0, 0, 0, 0])
            }
            let nearHeart = previous == "♡" || previous == "♥" || previous == "❤"
                || next == "♡" || next == "♥" || next == "❤"
            return GlyphDef(nearHeart ? 1 : 5, [0, 0, 0, 0, 0, 0, 0])
        }

        if let overridden = styleOverride(for: char, style: style, compactApostrophe: compactApostrophe) {
            return overridden
        }

        switch char {
        // Hearts (7×7)
        case "♡":
            return GlyphDef(7, [0x36, 0x49, 0x41, 0x41, 0x22, 0x14, 0x08])
        case "♥", "❤":
            return GlyphDef(7, [0x36, 0x7F, 0x7F, 0x7F, 0x3E, 0x1C, 0x08])

        // Kanji Date (5×7)
        case "年":
            return GlyphDef(5, [0x08, 0x0F, 0x12, 0x0F, 0x0A, 0x1F, 0x02])
        case "月":
            return GlyphDef(5, [0x0F, 0x09, 0x0F, 0x09, 0x0F, 0x09, 0x11])
        case "日":
            return GlyphDef(5, [0x0F, 0x09, 0x09, 0x0F, 0x09, 0x09, 0x0F])

        // Japanese Kana
        case "か":
            return GlyphDef(6, [0x14, 0x12, 0x3D, 0x12, 0x12, 0x22, 0x04])
        case "わ":
            return GlyphDef(6, [0x10, 0x36, 0x19, 0x11, 0x31, 0x11, 0x12])
        case "い":
            return GlyphDef(5, [0x10, 0x10, 0x12, 0x11, 0x11, 0x11, 0x08])
        case "は":
            return GlyphDef(6, [0x22, 0x2F, 0x22, 0x22, 0x26, 0x2B, 0x26])
        case "チ":
            return GlyphDef(6, [0x02, 0x1C, 0x04, 0x3F, 0x04, 0x04, 0x18])
        case "ー":
            return GlyphDef(5, [0x00, 0x00, 0x00, 0x0F, 0x00, 0x00, 0x00])
        case "ス":
            return GlyphDef(5, [0x00, 0x1E, 0x02, 0x02, 0x04, 0x0A, 0x11])
        case "ﾞ", "゛":
            return GlyphDef(3, [0x05, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00])
        case "お":
            return GlyphDef(6, [0x0A, 0x1D, 0x08, 0x1E, 0x29, 0x29, 0x12])
        case "め":
            return GlyphDef(6, [0x24, 0x2E, 0x15, 0x2D, 0x29, 0x29, 0x12])
        case "て":
            return GlyphDef(5, [0x1F, 0x04, 0x08, 0x08, 0x08, 0x08, 0x06])
        case "と":
            return GlyphDef(6, [0x10, 0x11, 0x16, 0x18, 0x20, 0x20, 0x1F])
        case "う":
            return GlyphDef(6, [0x1E, 0x00, 0x1E, 0x21, 0x01, 0x02, 0x0C])
        case "・", "·":
            return GlyphDef(4, [0x00, 0x00, 0x00, 0x06, 0x06, 0x00, 0x00])

        // Punctuation & Camera/EXIF Symbols
        case "'", "’":
            return compactApostrophe
                ? GlyphDef(2, [0x03, 0x03, 0x01, 0x02, 0x00, 0x00, 0x00])
                : GlyphDef(5, [0x03, 0x03, 0x01, 0x02, 0x00, 0x00, 0x00])
        case "\"", "“", "”":
            return GlyphDef(5, [0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00])
        case "!":
            return GlyphDef(3, [0x02, 0x02, 0x02, 0x02, 0x02, 0x00, 0x02])
        case "‼":
            return GlyphDef(5, [0x03, 0x03, 0x03, 0x03, 0x03, 0x00, 0x03])
        case "¡":
            return GlyphDef(3, [0x02, 0x00, 0x02, 0x02, 0x02, 0x02, 0x02])
        case "?":
            return GlyphDef(5, [0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04])
        case ".":
            return GlyphDef(2, [0x00, 0x00, 0x00, 0x00, 0x00, 0x03, 0x03])
        case ",":
            return GlyphDef(2, [0x00, 0x00, 0x00, 0x00, 0x03, 0x01, 0x02])
        case ":":
            return GlyphDef(2, [0x00, 0x03, 0x03, 0x00, 0x03, 0x03, 0x00])
        case "-":
            return GlyphDef(4, [0x00, 0x00, 0x00, 0x0F, 0x00, 0x00, 0x00])
        case "_":
            return GlyphDef(5, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F])
        case "=":
            return GlyphDef(4, [0x00, 0x00, 0x0F, 0x00, 0x0F, 0x00, 0x00])
        case "(":
            return GlyphDef(3, [0x01, 0x02, 0x04, 0x04, 0x04, 0x02, 0x01])
        case ")":
            return GlyphDef(3, [0x04, 0x02, 0x01, 0x01, 0x01, 0x02, 0x04])
        case "/":
            return GlyphDef(5, [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10])
        case "+":
            return GlyphDef(5, [0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00])
        case "±":
            return GlyphDef(5, [0x04, 0x04, 0x1F, 0x04, 0x04, 0x00, 0x1F])
        case "°":
            return GlyphDef(3, [0x02, 0x05, 0x02, 0x00, 0x00, 0x00, 0x00])
        case "&":
            return GlyphDef(5, [0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D])
        case "%":
            return GlyphDef(5, [0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03])
        case "*":
            return GlyphDef(5, [0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00])
        default:
            break
        }

        switch char.uppercased().first ?? char {
        // Numerals (5×7)
        case "0": return GlyphDef(5, [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E])
        case "1": return GlyphDef(5, [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E])
        case "2": return GlyphDef(5, [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F])
        case "3": return GlyphDef(5, [0x0E, 0x11, 0x01, 0x0E, 0x01, 0x11, 0x0E])
        case "4": return GlyphDef(5, [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02])
        case "5": return GlyphDef(5, [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E])
        case "6": return GlyphDef(5, [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E])
        case "7": return GlyphDef(5, [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08])
        case "8": return GlyphDef(5, [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E])
        case "9": return GlyphDef(5, [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C])

        // Uppercase Latin (5×7)
        case "A": return GlyphDef(5, [0x0E, 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11])
        case "B": return GlyphDef(5, [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E])
        case "C": return GlyphDef(5, [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E])
        case "D": return GlyphDef(5, [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C])
        case "E": return GlyphDef(5, [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F])
        case "F": return GlyphDef(5, [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10])
        case "G": return GlyphDef(5, [0x0E, 0x11, 0x10, 0x17, 0x11, 0x13, 0x0D])
        case "H": return GlyphDef(5, [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11])
        case "I": return GlyphDef(5, [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E])
        case "J": return GlyphDef(5, [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C])
        case "K": return GlyphDef(5, [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11])
        case "L": return GlyphDef(5, [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F])
        case "M": return GlyphDef(5, [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11])
        case "N": return GlyphDef(5, [0x11, 0x11, 0x19, 0x15, 0x13, 0x11, 0x11])
        case "O": return GlyphDef(5, [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E])
        case "P": return GlyphDef(5, [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10])
        case "Q": return GlyphDef(5, [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D])
        case "R": return GlyphDef(5, [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11])
        case "S": return GlyphDef(5, [0x0E, 0x11, 0x10, 0x0E, 0x01, 0x11, 0x0E])
        case "T": return GlyphDef(5, [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04])
        case "U": return GlyphDef(5, [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E])
        case "V": return GlyphDef(5, [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04])
        case "W": return GlyphDef(5, [0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A])
        case "X": return GlyphDef(5, [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11])
        case "Y": return GlyphDef(5, [0x11, 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04])
        case "Z": return GlyphDef(5, [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F])

        // Multi-language Caption Extensions (German, Spanish, French)
        case "Ä": return GlyphDef(5, [0x0A, 0x00, 0x0E, 0x11, 0x1F, 0x11, 0x11])
        case "Ö": return GlyphDef(5, [0x0A, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E])
        case "Ü": return GlyphDef(5, [0x0A, 0x00, 0x11, 0x11, 0x11, 0x11, 0x0E])
        case "Ñ": return GlyphDef(5, [0x0D, 0x12, 0x00, 0x19, 0x15, 0x13, 0x11])
        case "Œ": return GlyphDef(7, [0x3F, 0x48, 0x48, 0x4E, 0x48, 0x48, 0x3F])

        default: return GlyphDef(5, [0, 0, 0, 0, 0, 0, 0])
        }
    }

    /// Computes exact column-lattice placement (`colOffset` in matrix columns) and total width in columns.
    public static func layout(
        _ text: String,
        style: Style = .mesa,
        isDateFormat: Bool = false,
        compactApostrophe: Bool = false
    ) -> (items: [(char: Character, def: GlyphDef, colOffset: Int)], totalCols: Int) {
        let tokens = expandTokens(text, isDateFormat: isDateFormat, style: style)
        guard !tokens.isEmpty else { return ([], 0) }
        var items: [(char: Character, def: GlyphDef, colOffset: Int)] = []
        items.reserveCapacity(tokens.count)
        var cursor = 0
        for i in tokens.indices {
            let ch = tokens[i]
            let prev = i > 0 ? tokens[i - 1] : nil
            let next = i + 1 < tokens.count ? tokens[i + 1] : nil
            if ch == "ﾞ" && !items.isEmpty && !(style == .mesa && prev == "て") {
                cursor -= 1
            } else if i > 0 {
                let isHeart = ch == "♡" || ch == "♥" || ch == "❤"
                let prevHeart = prev == "♡" || prev == "♥" || prev == "❤"
                if (isHeart && prev != " ") || (prevHeart && ch != " ") {
                    cursor += 1
                }
            }
            let def = glyph(
                for: ch,
                style: style,
                previous: prev,
                next: next,
                compactApostrophe: compactApostrophe
            )
            let cols = max(1, min(7, def.width))
            items.append((ch, def, cursor))
            cursor += cols + 1
        }
        return (items, max(1, cursor - 1))
    }
}
