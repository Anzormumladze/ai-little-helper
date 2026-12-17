import AppKit
import ApplicationServices
import FreefallClient
import ScreenCaptureKit

/// Capture one window only. No display filter, OS input events, clipboard or raise/activate calls.
@main
struct WindowHelper {
    static func emit(_ value: Any) throws {
        FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: value))
    }

    static func eligible(_ window: SCWindow) -> Bool {
        window.isOnScreen && window.windowLayer == 0 && window.owningApplication != nil &&
            window.frame.width >= 40 && window.frame.height >= 40
    }

    static func sameBounds(_ lhs: CGRect?, _ rhs: CGRect) -> Bool {
        guard let lhs else { return false }
        return abs(lhs.minX - rhs.minX) < 1 && abs(lhs.minY - rhs.minY) < 1 &&
               abs(lhs.width - rhs.width) < 1 && abs(lhs.height - rhs.height) < 1
    }

    static func press(_ window: SCWindow, _ x: Int, _ y: Int) -> Bool {
        guard AXPermission.trusted, let app = window.owningApplication else { return false }
        let point = CGPoint(x: window.frame.minX + CGFloat(x), y: window.frame.minY + CGFloat(y))
        let root = AXNode.application(pid: app.processID)
        let candidates = root.windows.filter { sameBounds($0.frame, window.frame) }
        guard window.frame.contains(point), candidates.count == 1, let target = candidates.first,
              window.title == nil || window.title == target.title else { return false }
        let roles = ["AXButton", "AXRadioButton", "AXCheckBox", "AXTab", "AXDisclosureTriangle"]
        let excluded = ["AXCloseButton", "AXMinimizeButton", "AXZoomButton", "AXFullScreenButton"]
        var node = root.element(at: point)
        for _ in 0..<10 {
            guard let hit = node, hit.pid == app.processID, hit.role != "AXWindow" else { return false }
            if roles.contains(hit.role) {
                guard hit.enabled, !excluded.contains(hit.subrole), !hit.isSecure,
                      hit.frame?.contains(point) == true, hit.actions.contains(kAXPressAction),
                      let owner = hit.attr(kAXWindowAttribute), CFEqual(owner, target.element),
                      sameBounds(target.frame, window.frame) else { return false }
                return hit.perform(kAXPressAction)
            }
            node = hit.parent
        }
        return false
    }

    @MainActor static func main() async {
        let args = Array(CommandLine.arguments.dropFirst())
        if args == ["self-test"] {
            guard sameBounds(.zero,.zero), !sameBounds(nil,.zero),
                  !sameBounds(CGRect(x: 12, y: 0, width: 0, height: 0), .zero) else { exit(1) }
            return
        }
        if args == ["permissions"] {
            if !CGPreflightScreenCaptureAccess() { _ = CGRequestScreenCaptureAccess() }
            _ = AXPermission.check(prompt: true)
            return
        }
        guard CGPreflightScreenCaptureAccess() else { exit(2) }
        do {
            let windows = try await SCShareableContent.excludingDesktopWindows(true, onScreenWindowsOnly: true)
                .windows.filter(eligible)
            if args == ["list"] {
                try emit(windows.map { ["id": Int($0.windowID), "app": $0.owningApplication!.applicationName,
                                        "title": $0.title ?? ""] as [String: Any] })
                return
            }
            guard args.count >= 2, let id = UInt32(args[1]),
                  let window = windows.first(where: { $0.windowID == id }),
                  let app = window.owningApplication,
                  let launched = NSRunningApplication(processIdentifier: app.processID)?.launchDate
            else { exit(3) }
            let width = Int(window.frame.width), height = Int(window.frame.height)
            let identity = "\(id):\(app.processID):\(launched.timeIntervalSince1970):\(width):\(height)"
            if args[0] == "info" {
                try emit(["identity": identity, "width": width, "height": height])
                return
            }
            guard args.count >= 3, args[2] == identity else { exit(3) }
            if args[0] == "capture" {
                let filter = SCContentFilter(desktopIndependentWindow: window)
                let config = SCStreamConfiguration()
                config.width = width
                config.height = height
                config.showsCursor = false
                config.ignoreShadowsSingleWindow = true
                let image = try await SCScreenshotManager.captureImage(contentFilter: filter, configuration: config)
                guard let data = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:])
                else { exit(3) }
                FileHandle.standardOutput.write(data)
                return
            }
            guard args.count == 5, args[0] == "press", let x = Int(args[3]), let y = Int(args[4]),
                  press(window, x, y) else { exit(4) }
        } catch { exit(3) }
    }
}
