import AppKit
import Foundation

struct Results {
    var rows = [String]()
    var file: URL?
    var last = ""
    var transitions = ""
    mutating func load(_ text: String, folder: URL) {
        for line in text.components(separatedBy: .newlines) where !line.isEmpty {
            if let separator = line.range(of: " | Turn-on ") {
                last = String(line[..<separator.lowerBound])
                transitions = String(line[line.index(separator.lowerBound, offsetBy: 3)...])
            } else {
                last = line
            }
            if line.hasPrefix("Results: ") {
                let url = URL(fileURLWithPath: String(line.dropFirst(9)))
                if url.deletingLastPathComponent().resolvingSymlinksInPath().standardizedFileURL.path == folder.resolvingSymlinksInPath().standardizedFileURL.path {
                    file = url
                }
            }
        }
        guard let file = file, let csv = try? String(contentsOf: file, encoding: .utf8) else { return }
        rows = csv.components(separatedBy: .newlines).dropFirst().compactMap { line in
            let v = line.components(separatedBy: ",")
            guard v.count == 11, let target = Double(v[1]), let low = Double(v[2]), let high = Double(v[3]) else { return nil }
            func range(_ a: String, _ b: String) -> String {
                guard let x = Double(a), let y = Double(b) else { return "—" }
                return String(format: "%.2f–%.2f", x, y)
            }
            return String(format: "%5.1f   %6.2f–%-6.2f", target, low, high)
                + "    " + range(v[6], v[7]).padding(toLength: 14, withPad: " ", startingAt: 0)
                + range(v[8], v[9]).padding(toLength: 16, withPad: " ", startingAt: 0)
                + v[5].padding(toLength: 8, withPad: " ", startingAt: 0) + v[10]
        }
    }
}

class Bench: NSObject, NSWindowDelegate {
    let folder = URL(fileURLWithPath: FileManager.default.currentDirectoryPath, isDirectory: true)
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 830, height: 510),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
    let status = NSTextField(labelWithString: "Ready")
    let detail = NSTextField(wrappingLabelWithString: "Run starts the configured Chroma HV sweep.")
    let transitions = NSTextField(wrappingLabelWithString: "")
    let table = NSTextView()
    let run = NSButton(title: "Run", target: nil, action: nil)
    let stop = NSButton(title: "Stop", target: nil, action: nil)
    var process: Process?
    var timer: Timer?
    var output = URL(fileURLWithPath: "/dev/null")
    let check = NSButton(title: "Check bench (HV off)", target: nil, action: nil)
    var checking = false
    var stopped = false
    func show() {
        window.title = "RML bench test · Formula SAE 2026"
        window.delegate = self
        run.target = self; run.action = #selector(start)
        stop.target = self; stop.action = #selector(cancel); stop.isEnabled = false
        check.target = self; check.action = #selector(checkBench)
        let edit = NSButton(title: "Edit bench profile", target: self, action: #selector(profile))
        let buttons = NSStackView(views: [check, run, stop, edit])
        status.font = .boldSystemFont(ofSize: 30)
        table.isEditable = false; table.font = .monospacedSystemFont(ofSize: 12, weight: .regular)
        table.frame = NSRect(x: 0, y: 0, width: 780, height: 160)
        table.isVerticallyResizable = true; table.autoresizingMask = [.width]
        let scroll = NSScrollView(); scroll.hasVerticalScroller = true; scroll.documentView = table
        transitions.font = .monospacedDigitSystemFont(ofSize: 13, weight: .medium)
        transitions.isHidden = true
        let stack = NSStackView(views: [status, detail, transitions, buttons, scroll])
        stack.orientation = .vertical; stack.alignment = .leading; stack.spacing = 12
        let view = window.contentView!
        view.addSubview(stack); stack.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 20),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -20),
            stack.topAnchor.constraint(equalTo: view.topAnchor, constant: 18),
            stack.bottomAnchor.constraint(equalTo: view.bottomAnchor, constant: -18),
            scroll.widthAnchor.constraint(equalTo: stack.widthAnchor),
            detail.widthAnchor.constraint(equalTo: stack.widthAnchor),
            transitions.widthAnchor.constraint(equalTo: stack.widthAnchor)])
        window.minSize = NSSize(width: 790, height: 400)
        window.center(); window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
    }
    @objc func profile() {
        NSWorkspace.shared.open([folder.appendingPathComponent("rml_bench.toml")],
          withApplicationAt: URL(fileURLWithPath: "/System/Applications/TextEdit.app"),
          configuration: .init(), completionHandler: nil)
    }
    @objc func start() { launch(checkOnly: false) }
    @objc func checkBench() { launch(checkOnly: true) }
    func launch(checkOnly: Bool) {
        guard process == nil else { return }
        checking = checkOnly
        let p = Process()
        let venv = folder.appendingPathComponent(".venv/bin/python")
        p.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        let python = FileManager.default.isExecutableFile(atPath: venv.path) ? venv.path : (ProcessInfo.processInfo.environment["RML_PYTHON"] ?? "python3")
        p.arguments = [python, "-u", "rml_scope_test.py", checkOnly ? "--check-bench" : "--auto", "rml_bench.toml"]
        p.currentDirectoryURL = folder
        output = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        FileManager.default.createFile(atPath: output.path, contents: nil)
        do {
            let stream = try FileHandle(forWritingTo: output)
            defer { try? stream.close() }
            p.standardOutput = stream; p.standardError = stream
            try p.run()
        } catch { status.stringValue = "ERROR"; detail.stringValue = error.localizedDescription; return }
        stopped = false; process = p; run.isEnabled = false; check.isEnabled = false; stop.isEnabled = true
        status.stringValue = "Running"; status.textColor = .labelColor; table.string = ""
        detail.stringValue = "Checking bench configuration and instruments…"
        transitions.stringValue = "Turn-on pending | Turn-off pending"
        transitions.isHidden = checkOnly
        timer = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in self?.refresh() }
    }
    func refresh() {
        guard let p = process else { return }
        let finished = !p.isRunning
        var results = Results()
        results.load((try? String(contentsOf: output, encoding: .utf8)) ?? "", folder: folder)
        if !results.rows.isEmpty {
            table.string = (["Set V   Measured HV (V)     Flash (Hz)    Lamp on (%)     Cycles  Result"] + results.rows).joined(separator: "\n")
        }
        if !results.last.isEmpty { detail.stringValue = results.last }
        if !results.transitions.isEmpty { transitions.stringValue = results.transitions }
        guard finished else { return }
        timer?.invalidate(); timer = nil; process = nil; run.isEnabled = true; check.isEnabled = true; stop.isEnabled = false
        let label: String
        if results.last.contains("shutdown") && results.last.contains("confirm") { label = "SHUTDOWN ERROR" }
        else if stopped { label = "STOPPED" }
        else if checking && p.terminationStatus == 0 { label = "BENCH CHECK OK" }
        else if p.terminationStatus == 0 && !results.rows.isEmpty { label = "PASS" }
        else if p.terminationStatus == 2 && !results.rows.isEmpty { label = "REVIEW" }
        else { label = results.last.contains("FAIL") ? "FAIL" : "ERROR" }
        status.stringValue = label
        status.textColor = (label == "PASS" || label == "BENCH CHECK OK") ? .systemGreen : (label == "REVIEW" ? .systemOrange : .systemRed)
        if p.terminationStatus != 0 && p.terminationStatus != 2 {
            let saved = folder.appendingPathComponent("rml_error_" + output.lastPathComponent + ".log")
            try? FileManager.default.moveItem(at: output, to: saved)
        } else {
            try? FileManager.default.removeItem(at: output)
        }
    }
    @objc func cancel() {
        guard let p = process, p.isRunning else { return }
        stopped = true; stop.isEnabled = false; status.stringValue = "Stopping…"; p.interrupt()
    }
    func windowShouldClose(_ sender: NSWindow) -> Bool {
        if process != nil { cancel(); return false }
        NSApp.terminate(nil); return true
    }
}
if CommandLine.arguments.contains("--check-results") {
    var r = Results()
    let file = URL(fileURLWithPath: CommandLine.arguments.last!)
    r.load("Results: " + file.path, folder: file.deletingLastPathComponent())
    print(r.rows.joined(separator: "\n"))
} else {
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    let bench = Bench()
    bench.show(); app.run()
}
