import SwiftUI

struct OnboardingContainerView: View {
    @Bindable var store: AppStateStore

    var body: some View {
        VStack(alignment: .leading, spacing: 24) {
            VStack(alignment: .leading, spacing: 8) {
                Text("第 \(store.state.step.rawValue + 1) 步，共 \(OnboardingStep.allCases.count) 步")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)

                Text(OnboardingCopy.title(for: store.state.step))
                    .font(.largeTitle)
                    .fontWeight(.semibold)

                Text(OnboardingCopy.subtitle(for: store.state.step))
                    .foregroundStyle(.secondary)
            }

            Divider()

            Group {
                switch store.state.step {
                case .welcome:
                    WelcomeStepView()
                case .safetyBoundary:
                    SafetyBoundaryStepView(store: store)
                case .localNetwork:
                    LocalNetworkStepView()
                case .wifiInformation:
                    WiFiInformationStepView(store: store)
                case .defaultMode:
                    DefaultModeStepView(store: store)
                case .completion:
                    CompletionStepView(store: store)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)

            Divider()

            HStack {
                if store.state.step != .welcome {
                    Button("返回") {
                        store.goBackOnboarding()
                    }
                }

                Spacer()

                if store.state.step == .completion {
                    Button("开始使用") {
                        store.completeOnboarding()
                    }
                    .buttonStyle(.borderedProminent)
                } else {
                    Button("继续") {
                        store.advanceOnboarding()
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(!store.state.canAdvance)
                }
            }
        }
        .padding(32)
    }
}
