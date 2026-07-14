import SwiftUI

struct ContentView: View {
    @Bindable var store: AppStateStore

    var body: some View {
        if store.didCompleteOnboarding {
            ReadyShellView()
        } else {
            OnboardingContainerView(store: store)
        }
    }
}

#Preview {
    ContentView(store: AppStateStore.live())
}
