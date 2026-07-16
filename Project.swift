import ProjectDescription

let project = Project(
    name: "WiFiGuard",
    options: .options(
        automaticSchemesOptions: .enabled(),
        defaultKnownRegions: ["en", "zh-Hans"],
        developmentRegion: "en"
    ),
    targets: [
        .target(
            name: "WiFiGuard",
            destinations: [.mac],
            product: .app,
            bundleId: "com.bashneverdie.WiFiGuard",
            deploymentTargets: .macOS("26.0"),
            infoPlist: .extendingDefault(with: [
                "CFBundleDisplayName": .string("WiFiGuard"),
                "LSApplicationCategoryType": .string("public.app-category.productivity"),
                "NSLocationUsageDescription": .string("用于在您明确允许后识别当前 Wi-Fi；不会记录您的物理位置。"),
                "NSLocationWhenInUseUsageDescription": .string("用于在您明确允许后识别当前 Wi-Fi；不会记录您的物理位置。"),
            ]),
            sources: ["WiFiGuard/Sources/**"],
            resources: ["WiFiGuard/Resources/**"]
        ),
        .target(
            name: "WiFiGuardTests",
            destinations: [.mac],
            product: .unitTests,
            bundleId: "com.bashneverdie.WiFiGuard.Tests",
            deploymentTargets: .macOS("26.0"),
            infoPlist: .default,
            sources: ["WiFiGuardTests/**"],
            dependencies: [
                .target(name: "WiFiGuard"),
            ]
        ),
        .target(
            name: "WiFiGuardUITests",
            destinations: [.mac],
            product: .uiTests,
            bundleId: "com.bashneverdie.WiFiGuard.UITests",
            deploymentTargets: .macOS("26.0"),
            infoPlist: .default,
            sources: ["WiFiGuardUITests/**"],
            dependencies: [
                .target(name: "WiFiGuard"),
            ]
        ),
    ],
    schemes: [
        .scheme(
            name: "WiFiGuard",
            shared: true,
            buildAction: .buildAction(targets: ["WiFiGuard"]),
            testAction: .targets(["WiFiGuardTests", "WiFiGuardUITests"]),
            runAction: .runAction(configuration: .debug),
            archiveAction: .archiveAction(configuration: .release)
        ),
    ]
)
