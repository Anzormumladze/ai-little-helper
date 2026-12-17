// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "WindowHelper",
    platforms: [.macOS(.v14)],
    dependencies: [.package(path: "../vendor/freefall/app")],
    targets: [
        .executableTarget(
            name: "WindowHelper",
            dependencies: [.product(name: "FreefallClient", package: "app")],
            swiftSettings: [.swiftLanguageMode(.v5)]
        )
    ]
)
