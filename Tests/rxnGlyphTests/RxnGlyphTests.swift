import XCTest
@testable import rxnGlyph

final class RxnGlyphTests: XCTestCase {
    func testOverriddenCharactersAndDivergentBitmaps() {
        XCTAssertEqual(RxnGlyph.overriddenCharacters, ["A", "Y", "!", "ﾞ"])

        XCTAssertEqual(
            RxnGlyph.glyph(for: "A", style: .mesa),
            RxnGlyph.GlyphDef(5, [0x0E, 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11])
        )
        XCTAssertEqual(
            RxnGlyph.glyph(for: "A", style: .dot),
            RxnGlyph.GlyphDef(5, [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11])
        )

        XCTAssertEqual(
            RxnGlyph.glyph(for: "Y", style: .mesa),
            RxnGlyph.GlyphDef(5, [0x11, 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04])
        )
        XCTAssertEqual(
            RxnGlyph.glyph(for: "Y", style: .dot),
            RxnGlyph.GlyphDef(5, [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04])
        )

        XCTAssertEqual(
            RxnGlyph.glyph(for: "!", style: .mesa),
            RxnGlyph.GlyphDef(3, [0x02, 0x02, 0x02, 0x02, 0x02, 0x00, 0x02])
        )
        XCTAssertEqual(
            RxnGlyph.glyph(for: "!", style: .dot),
            RxnGlyph.GlyphDef(4, [0x03, 0x03, 0x03, 0x03, 0x03, 0x00, 0x03])
        )

        XCTAssertEqual(
            RxnGlyph.glyph(for: "ﾞ", style: .mesa),
            RxnGlyph.GlyphDef(3, [0x05, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00])
        )
        XCTAssertEqual(
            RxnGlyph.glyph(for: "ﾞ", style: .dot),
            RxnGlyph.GlyphDef(3, [0x02, 0x05, 0x02, 0x00, 0x00, 0x00, 0x00])
        )
    }

    func testSharedBaseParity() {
        let shared: [(Character, RxnGlyph.GlyphDef)] = [
            ("7", RxnGlyph.GlyphDef(5, [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08])),
            ("D", RxnGlyph.GlyphDef(5, [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C])),
            ("G", RxnGlyph.GlyphDef(5, [0x0E, 0x11, 0x10, 0x17, 0x11, 0x13, 0x0D])),
            ("N", RxnGlyph.GlyphDef(5, [0x11, 0x11, 0x19, 0x15, 0x13, 0x11, 0x11])),
            ("チ", RxnGlyph.GlyphDef(6, [0x02, 0x1C, 0x04, 0x3F, 0x04, 0x04, 0x18])),
            ("お", RxnGlyph.GlyphDef(6, [0x0A, 0x1D, 0x08, 0x1E, 0x29, 0x29, 0x12])),
            ("め", RxnGlyph.GlyphDef(6, [0x24, 0x2E, 0x15, 0x2D, 0x29, 0x29, 0x12])),
            ("て", RxnGlyph.GlyphDef(5, [0x1F, 0x04, 0x08, 0x08, 0x08, 0x08, 0x06])),
            ("と", RxnGlyph.GlyphDef(6, [0x10, 0x11, 0x16, 0x18, 0x20, 0x20, 0x1F])),
            ("う", RxnGlyph.GlyphDef(6, [0x1E, 0x00, 0x1E, 0x21, 0x01, 0x02, 0x0C])),
        ]
        for (ch, expected) in shared {
            XCTAssertEqual(RxnGlyph.glyph(for: ch, style: .mesa), expected)
            XCTAssertEqual(RxnGlyph.glyph(for: ch, style: .dot), expected)
        }
    }

    func testSentenceColumnTotals() {
        XCTAssertEqual(RxnGlyph.layout("はい!! チーズ", style: .mesa).totalCols, 46)
        XCTAssertEqual(RxnGlyph.layout("♥お・め・で・と・う♥", style: .mesa).totalCols, 75)
        XCTAssertEqual(RxnGlyph.layout("♥お・め・で・と・う♥", style: .dot).totalCols, 74)
        XCTAssertEqual(RxnGlyph.layout("ICH LIEBE DICH♥", style: .mesa).totalCols, 92)
        XCTAssertEqual(RxnGlyph.layout("ICH LIEBE DICH♥", style: .dot).totalCols, 92)
        XCTAssertEqual(RxnGlyph.layout("かわいい !!", style: .mesa).totalCols, 31)
        XCTAssertEqual(RxnGlyph.layout("かわいい !!", style: .dot).totalCols, 30)
        XCTAssertEqual(RxnGlyph.layout("'22年 3月29日", style: .mesa, isDateFormat: true).totalCols, 59)
    }
}
