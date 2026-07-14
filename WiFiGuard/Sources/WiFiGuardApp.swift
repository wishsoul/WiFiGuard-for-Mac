import SwiftUI

@main
struct WiFiGuardApp: App {
    @State private var store = AppStateStore.live()

    var body: some Scene {
        WindowGroup {
            ContentView(store: store)
                .frame(minWidth: 620, minHeight: 480)
        }
    }
}
