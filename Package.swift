// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "rxnGlyph",
    products: [
        .library(name: "rxnGlyph", targets: ["rxnGlyph"]),
    ],
    targets: [
        .target(name: "rxnGlyph"),
        .testTarget(name: "rxnGlyphTests", dependencies: ["rxnGlyph"]),
    ]
)
