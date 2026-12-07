import AppKit
import CoreText
import Carbon.HIToolbox

final class PanelFrame: NSView {
    var fillOpacity: CGFloat = 0.76 { didSet { needsDisplay = true } }

    override func draw(_ dirtyRect: NSRect) {
        let outline = NSBezierPath(roundedRect: bounds.insetBy(dx: 2, dy: 2),
                                   xRadius: 10, yRadius: 10)
        NSColor(srgbRed: 0.04, green: 0.06, blue: 0.09, alpha: fillOpacity).setFill()
        outline.fill()
        // The dark outer edge stays visible against light editors.
        NSColor(srgbRed: 0.04, green: 0.11, blue: 0.16, alpha: 1).setStroke()
        outline.lineWidth = 4
        outline.stroke()
        NSColor(srgbRed: 0.38, green: 0.85, blue: 1.0, alpha: 1).setStroke()
        outline.lineWidth = 2
        outline.stroke()
    }
}

final class AnswerTextView: NSTextView {
    var codeBlocks: [NSRange] = [] { didSet { needsDisplay = true } }
    var codeOpacity: CGFloat = 0.65 { didSet { needsDisplay = true } }

    override func draw(_ dirtyRect: NSRect) {
        if codeOpacity > 0, let layout = layoutManager, let container = textContainer {
            NSColor(srgbRed: 0.32, green: 0.42, blue: 0.54, alpha: codeOpacity).setFill()
            for block in codeBlocks {
                let glyphs = layout.glyphRange(forCharacterRange: block, actualCharacterRange: nil)
                let lines = layout.boundingRect(forGlyphRange: glyphs, in: container)
                let rect = NSRect(x: textContainerOrigin.x, y: textContainerOrigin.y + lines.minY,
                                  width: container.containerSize.width, height: lines.height)
                if rect.intersects(dirtyRect) {
                    NSBezierPath(roundedRect: rect, xRadius: 5, yRadius: 5).fill()
                }
            }
        }
        super.draw(dirtyRect)
    }
}

// The panel follows this process's lifetime. Input is newline-delimited JSON.
final class Overlay: NSObject, NSApplicationDelegate {
    let panel = NSPanel(contentRect: NSRect(x: 0, y: 0, width: 380, height: 34),
                        styleMask: [.borderless, .nonactivatingPanel],
                        backing: .buffered, defer: false)
    let output = AnswerTextView()
    let panelFrame = PanelFrame()
    let scroll = NSScrollView()
    let status = NSTextField(labelWithString: "Chọn cửa sổ hoặc tab")
    var pointSize: CGFloat = 12
    func resizePanel(_ size: String) {
        guard let frame = NSScreen.screens.first?.visibleFrame else { return }
        let fractions: (width: CGFloat, height: CGFloat)
        switch size {
        case "left", "right": fractions = (0.24, 0.70); pointSize = 12
        case "medium": fractions = (0.48, 0.52); pointSize = 12
        case "extra": fractions = (0.85, 0.83); pointSize = 16
        default: fractions = (0.68, 0.70); pointSize = 14
        }
        panel.setContentSize(NSSize(width: (frame.width * fractions.width).rounded(),
                                    height: (frame.height * fractions.height).rounded()))
        let left: CGFloat
        switch size {
        case "right": left = frame.maxX - panel.frame.width - 8
        case "left": left = frame.minX + 8
        case "medium": left = frame.minX + (frame.width - panel.frame.width) * 0.72
        default: left = frame.midX - panel.frame.width / 2
        }
        panel.setFrameTopLeftPoint(NSPoint(x: left,
                                           y: frame.maxY - frame.height * 0.09))
        status.font = .systemFont(ofSize: pointSize, weight: .ultraLight)
    }
    var textOpacity: CGFloat = 0.82

    private var shortcuts: [EventHotKeyRef] = []
    private var hotKeyHandler: EventHandlerRef?
    private let shortcutSignature: OSType = 0x4D534352

    private var toggleKey: EventHotKeyRef?
    private var toggleKeyName = ""
    private var reviewKey: EventHotKeyRef?
    private var readKey: EventHotKeyRef?
    private var readKeyName = ""
    private var scrollKeyCount = 0

    private var wantsVisible = true
    private var transition = 0

    private func setVisible(_ visible: Bool) {
        guard visible != wantsVisible else { return }
        wantsVisible = visible
        FileHandle.standardOutput.write(Data((visible ? "visible\n" : "hidden\n").utf8))
        transition += 1
        let current = transition
        if visible {
            if !panel.isVisible { panel.alphaValue = 0 }
            panel.orderFrontRegardless()
        }
        NSAnimationContext.runAnimationGroup({ context in
            context.duration = NSWorkspace.shared.accessibilityDisplayShouldReduceMotion ? 0 : 0.16
            panel.animator().alphaValue = visible ? 1 : 0
        }, completionHandler: { [weak self] in
            guard let self, self.transition == current, !visible else { return }
            self.panel.orderOut(nil)
        })
    }

    func registerKeys() {
        var specs = [kEventHotKeyPressed, kEventHotKeyReleased].map {
            EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32($0))
        }
        let target = GetApplicationEventTarget()
        let installed = InstallEventHandler(target, { _, event, context in
            guard let context, let event else { return OSStatus(eventNotHandledErr) }
            let overlay = Unmanaged<Overlay>.fromOpaque(context).takeUnretainedValue()
            var key = EventHotKeyID()
            let read = GetEventParameter(event, EventParamName(kEventParamDirectObject),
                EventParamType(typeEventHotKeyID), nil, MemoryLayout<EventHotKeyID>.size, nil, &key)
            guard read == noErr, key.signature == overlay.shortcutSignature else { return OSStatus(eventNotHandledErr) }
            if key.id == 4 {
                if GetEventKind(event) == UInt32(kEventHotKeyReleased) {
                    overlay.setVisible(!overlay.wantsVisible)
                }
            } else if key.id == 3 {
                if overlay.readKey != nil && GetEventKind(event) == UInt32(kEventHotKeyReleased) {
                    overlay.status.stringValue = "Đã nhận yêu cầu đọc đề…"
                    FileHandle.standardOutput.write(Data("read\n".utf8))
                }
            } else if key.id == 5 {
                if overlay.reviewKey != nil && GetEventKind(event) == UInt32(kEventHotKeyReleased) {
                    overlay.status.stringValue = "Đã nhận yêu cầu kiểm tra code…"
                    FileHandle.standardOutput.write(Data("review\n".utf8))
                }
            } else if GetEventKind(event) == UInt32(kEventHotKeyPressed) {
                overlay.scrollAnswer(down: key.id == 2)
            }
            return noErr
        }, 2, &specs, Unmanaged.passUnretained(self).toOpaque(), &hotKeyHandler)
        guard installed == noErr else { return }
        setToggleShortcut("Enter")
        for (index, code) in [kVK_ANSI_4, kVK_ANSI_5].enumerated() {
            let id = EventHotKeyID(signature: shortcutSignature, id: UInt32(index + 1))
            var key: EventHotKeyRef?
            if RegisterEventHotKey(UInt32(code), UInt32(optionKey), id, target, 0, &key) == noErr, let key {
                shortcuts.append(key)
                scrollKeyCount += 1
            }
        }
    }

    func setToggleShortcut(_ name: String) {
        if name == toggleKeyName && toggleKey != nil { return }
        if let toggleKey { UnregisterEventHotKey(toggleKey) }
        toggleKey = nil
        toggleKeyName = name
        let code: Int
        switch name {
        case "Insert": code = kVK_Help // Insert on extended Mac keyboards.
        case "Delete": code = kVK_ForwardDelete
        default: code = kVK_Return
        }
        let id = EventHotKeyID(signature: shortcutSignature, id: 4)
        RegisterEventHotKey(UInt32(code), UInt32(shiftKey), id, GetApplicationEventTarget(), 0, &toggleKey)
    }

    func setSourceShortcuts(_ name: String) {
        if name.isEmpty {
            if let reviewKey { UnregisterEventHotKey(reviewKey) }
            reviewKey = nil
        } else if reviewKey == nil {
            let id = EventHotKeyID(signature: shortcutSignature, id: 5)
            RegisterEventHotKey(UInt32(kVK_ANSI_2), UInt32(optionKey), id, GetApplicationEventTarget(), 0, &reviewKey)
        }
        if name == readKeyName && readKey != nil { return }
        if let readKey { UnregisterEventHotKey(readKey) }
        readKey = nil
        readKeyName = name
        let code: Int
        switch name {
        case "Option1": code = kVK_ANSI_1
        case "Option6": code = kVK_ANSI_6
        default: return
        }
        let id = EventHotKeyID(signature: shortcutSignature, id: 3)
        RegisterEventHotKey(UInt32(code), UInt32(optionKey), id, GetApplicationEventTarget(), 0, &readKey)
    }

    func unregisterKeys() {
        if let toggleKey { UnregisterEventHotKey(toggleKey) }
        toggleKey = nil
        setSourceShortcuts("")
        for key in shortcuts { UnregisterEventHotKey(key) }
        shortcuts.removeAll()
        if let hotKeyHandler { RemoveEventHandler(hotKeyHandler); self.hotKeyHandler = nil }
    }

    func applicationWillTerminate(_ notification: Notification) {
        unregisterKeys()
    }

    func scrollAnswer(down: Bool) {
        let clip = scroll.contentView
        var bounds = clip.bounds
        bounds.origin.y += (down ? 1 : -1) * max(pointSize * 3, bounds.height * 0.65)
        clip.scroll(to: clip.constrainBoundsRect(bounds).origin)
        scroll.reflectScrolledClipView(clip)
    }

    func renderAnswer(_ text: String) {
        let result = NSMutableAttributedString()
        let bodyFont = NSFont.systemFont(ofSize: pointSize, weight: .ultraLight)
        let codeFont = NSFont(name: "IBMPlexMono-Thin", size: pointSize) ?? .monospacedSystemFont(ofSize: pointSize, weight: .light)
        let codeStyle = NSMutableParagraphStyle()
        codeStyle.firstLineHeadIndent = 4
        codeStyle.headIndent = 4
        codeStyle.tailIndent = -4
        var blockStart: Int?
        var blocks: [NSRange] = []
        func finishBlock() {
            if let start = blockStart, result.length > start {
                blocks.append(NSRange(location: start, length: result.length - start))
            }
            blockStart = nil
        }
        for line in text.components(separatedBy: "\n") {
            if line.trimmingCharacters(in: .whitespaces).hasPrefix("```") {
                if blockStart == nil { blockStart = result.length }
                else { finishBlock() }
                continue
            }
            let inCode = blockStart != nil
            let heading = ["Clarify the task", "Brute force", "Optimized approach", "Walkthrough", "Test cases", "Edge cases", "Bug found", "Looks correct", "Insufficient information"].contains(line.trimmingCharacters(in: CharacterSet(charactersIn: "#*: ")))
            let font = inCode ? codeFont : (heading ? NSFont.systemFont(ofSize: pointSize, weight: .thin) : bodyFont)
            var attributes: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: NSColor(srgbRed: 1, green: 0.90, blue: 0.35, alpha: textOpacity)]
            if inCode {
                attributes[.paragraphStyle] = codeStyle
                attributes[.foregroundColor] = NSColor(srgbRed: 1, green: 0.90, blue: 0.35, alpha: textOpacity)
            }
            result.append(NSAttributedString(string: line + "\n", attributes: attributes))
        }
        finishBlock()
        panelFrame.layoutSubtreeIfNeeded()
        let viewport = scroll.contentSize
        output.setFrameSize(NSSize(width: viewport.width, height: max(output.frame.height, viewport.height)))
        output.textStorage?.setAttributedString(result)
        output.codeBlocks = blocks
        if let layout = output.layoutManager, let container = output.textContainer {
            layout.ensureLayout(for: container)
            let height = ceil(layout.usedRect(for: container).height) + 2 * output.textContainerInset.height
            output.setFrameSize(NSSize(width: viewport.width, height: max(height, viewport.height)))
        }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        panel.title = "Lời giải"
        panel.level = .floating
        panel.hidesOnDeactivate = false
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.sharingType = .none
        panel.isReleasedWhenClosed = false
        panel.hasShadow = false
        panel.ignoresMouseEvents = true
        panel.isMovableByWindowBackground = true
        scroll.drawsBackground = false
        scroll.hasVerticalScroller = true
        output.isVerticallyResizable = true
        output.isHorizontallyResizable = false
        output.maxSize = NSSize(width: CGFloat.greatestFiniteMagnitude, height: CGFloat.greatestFiniteMagnitude)
        output.isEditable = false
        output.drawsBackground = false
        if let path = CommandLine.arguments.dropFirst().first {
            CTFontManagerRegisterFontsForURL(URL(fileURLWithPath: path) as CFURL, .process, nil)
        }
        output.textColor = NSColor(srgbRed: 1, green: 0.90, blue: 0.35, alpha: 1)
        output.textContainerInset = NSSize(width: 6, height: 6)
        output.autoresizingMask = [.width]
        output.textContainer?.widthTracksTextView = true
        scroll.documentView = output
        status.alphaValue = 0.82
        status.maximumNumberOfLines = 3
        status.lineBreakMode = .byWordWrapping
        status.textColor = NSColor(srgbRed: 1, green: 0.90, blue: 0.35, alpha: 1)
        panel.contentView = panelFrame
        for view in [status as NSView, scroll as NSView] {
            view.translatesAutoresizingMaskIntoConstraints = false
            panelFrame.addSubview(view)
        }
        NSLayoutConstraint.activate([
            status.topAnchor.constraint(equalTo: panelFrame.topAnchor, constant: 10),
            status.leadingAnchor.constraint(equalTo: panelFrame.leadingAnchor, constant: 14),
            status.trailingAnchor.constraint(equalTo: panelFrame.trailingAnchor, constant: -14),
            scroll.topAnchor.constraint(equalTo: status.bottomAnchor, constant: 8),
            scroll.leadingAnchor.constraint(equalTo: status.leadingAnchor),
            scroll.trailingAnchor.constraint(equalTo: status.trailingAnchor),
            scroll.bottomAnchor.constraint(equalTo: panelFrame.bottomAnchor, constant: -12)
        ])
        registerKeys()
        resizePanel("medium")
        wantsVisible = !CommandLine.arguments.dropFirst(2).contains("--hidden")
        if wantsVisible { panel.orderFrontRegardless() }
        FileHandle.standardOutput.write(Data((wantsVisible ? "visible\n" : "hidden\n").utf8))
        DispatchQueue.global().async {
            while let line = readLine() {
                guard let fields = try? JSONDecoder().decode([String:String].self, from: Data(line.utf8)) else { continue }
                DispatchQueue.main.async {
                    switch fields["visibility"] {
                    case "hide": self.setVisible(false)
                    case "show": self.setVisible(true)
                    default: break
                    }
                    if let value = fields["background"], let alpha = Double(value) {
                        self.panelFrame.fillOpacity = min(1, max(0, alpha))
                    }
                    if let value = fields["codeOpacity"], let alpha = Double(value), alpha.isFinite {
                        self.output.codeOpacity = min(1, max(0, alpha))
                    }
                    if let value = fields["textOpacity"], let alpha = Double(value), alpha.isFinite {
                        self.textOpacity = min(1, max(0.15, alpha))
                        self.status.alphaValue = self.textOpacity
                    }
                    if let name = fields["toggleKey"] { self.setToggleShortcut(name) }
                    if let name = fields["readKey"] { self.setSourceShortcuts(name) }
                    if let pass = fields["pass"] { self.panel.ignoresMouseEvents = pass == "true" }
                    if let size = fields["size"] { self.resizePanel(size) }
                    if let answer = fields["answer"] { self.renderAnswer(answer) }
                    guard let message = fields["status"] else { return }
                    if message == "Lời giải" || message == "Lời giải mẫu" {
                        let hint = self.scrollKeyCount == 2 ? "Option (⌥) + 4 cuộn lên · Option (⌥) + 5 cuộn xuống" : "Tắt bấm xuyên để cuộn bằng chuột"
                        self.status.stringValue = message + "   ·   " + hint
                    } else {
                        self.status.stringValue = self.readKey == nil && !self.readKeyName.isEmpty ? message + " · Phím đọc đề đang bận. Dùng nút Đọc đề ngay." : message
                    }
                    if self.toggleKey == nil {
                        self.status.stringValue += " · Phím ẩn/hiện đang bận. Đổi phím trong Tùy chỉnh khung nổi."
                    }
                    if !self.readKeyName.isEmpty && self.reviewKey == nil {
                        self.status.stringValue += " · Option (⌥) + 2 chưa khả dụng. Dùng nút Kiểm tra code."
                    }
                }
            }
            DispatchQueue.main.async { NSApp.terminate(nil) }
        }
    }
}
let app = NSApplication.shared
let delegate = Overlay()
app.setActivationPolicy(.accessory)
app.delegate = delegate
app.run()
