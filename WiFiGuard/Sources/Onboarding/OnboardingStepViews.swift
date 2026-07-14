import SwiftUI

struct WelcomeStepView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Label("先从明确的边界开始", systemImage: "checkmark.shield")
                .font(.title3)

            Text("WiFiGuard 会先说明每项权限的用途。您可以跳过可选权限，且当前版本不会发现、扫描或探测网络。")
                .fixedSize(horizontal: false, vertical: true)
        }
    }
}

struct SafetyBoundaryStepView: View {
    @Bindable var store: AppStateStore

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            Text("请仅在自己拥有或明确获授权管理的网络中使用 WiFiGuard。请勿将它用于公共 Wi-Fi、他人设备或未获授权的网络。")
                .fixedSize(horizontal: false, vertical: true)

            Toggle(
                OnboardingCopy.safeUseAcknowledgement,
                isOn: Binding(
                    get: { store.state.acknowledgedSafeUse },
                    set: { store.setSafeUseAcknowledged($0) }
                )
            )
            .toggleStyle(.checkbox)
        }
    }
}

struct LocalNetworkStepView: View {
    var body: some View {
        PermissionStatusCard(
            title: "本地网络",
            status: OnboardingCopy.localNetworkStatus,
            detail: "本版本不会请求本地网络权限，也不会为了触发系统提示而进行网络访问。未来仅会在您主动发起、并通过策略网关授权的家庭或实验室网络操作前请求。",
            systemImage: "network"
        )
    }
}

struct WiFiInformationStepView: View {
    @Bindable var store: AppStateStore

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            PermissionStatusCard(
                title: "WiFi 信息",
                status: store.state.locationPermission.displayName,
                detail: "位置授权由 macOS 用于处理当前 WiFi 信息。WiFiGuard 不会保存您的物理位置。",
                systemImage: "wifi"
            )

            if store.state.locationPermission == .notDetermined {
                HStack {
                    Button("允许识别当前 WiFi") {
                        Task {
                            await store.requestLocationPermission()
                        }
                    }
                    .buttonStyle(.borderedProminent)

                    Button("暂不允许") {
                        store.skipLocationPermission()
                    }
                }
            } else if store.state.locationPermission == .denied || store.state.locationPermission == .restricted {
                Text("您可以稍后在系统设置中调整位置授权。")
                    .foregroundStyle(.secondary)
            }
        }
    }
}

struct DefaultModeStepView: View {
    @Bindable var store: AppStateStore

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            ForEach(DefaultMode.allCases, id: \.self) { mode in
                Button {
                    store.selectDefaultMode(mode)
                } label: {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(mode == .dailyProtection ? "日常保护" : "安全学习")
                            .fontWeight(.semibold)
                        Text(mode == .dailyProtection ? "以日常家庭网络的安全提醒为主。" : "以获授权实验室网络的学习流程为主。")
                            .font(.subheadline)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .buttonStyle(.bordered)
                .tint(store.state.selectedMode == mode ? .accentColor : .secondary)
            }
        }
    }
}

struct CompletionStepView: View {
    @Bindable var store: AppStateStore

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            PermissionStatusCard(
                title: "通知",
                status: store.state.notificationPermission.displayName,
                detail: "通知为可选项，仅用于未来的应用内提醒。",
                systemImage: "bell"
            )

            if store.state.notificationPermission == .notDetermined {
                HStack {
                    Button("允许通知") {
                        Task {
                            await store.requestNotificationPermission()
                        }
                    }
                    .buttonStyle(.borderedProminent)

                    Button("暂不允许") {
                        store.skipNotificationPermission()
                    }
                }
            }
        }
    }
}

struct PermissionStatusCard: View {
    let title: String
    let status: String
    let detail: String
    let systemImage: String

    var body: some View {
        GroupBox {
            VStack(alignment: .leading, spacing: 8) {
                Text("状态：\(status)")
                    .fontWeight(.medium)
                Text(detail)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.top, 4)
        } label: {
            Label(title, systemImage: systemImage)
        }
    }
}
