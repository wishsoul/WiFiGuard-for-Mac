import SwiftUI

struct ReadyShellView: View {
    var body: some View {
        ContentUnavailableView(
            "准备就绪",
            systemImage: "checkmark.shield",
            description: Text("首启设置已完成，尚未开始任何网络检查。")
        )
    }
}
