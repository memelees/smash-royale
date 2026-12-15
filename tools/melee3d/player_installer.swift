// Smash Royale Setup for Mac: two discs in, one game out.
//
// This window only asks and reports. Recognising discs and building the game
// is done by the game app's own worker (player_launcher.py --worker).
import AppKit
import SwiftUI
import UniformTypeIdentifiers

struct Disc: Decodable, Equatable {
    let path: String, name: String, archive: String, format: String, size: Int64
}

struct Survey: Decodable {
    struct Problem: Decodable { let name: String, message: String }
    let discs: [String: Disc]
    let problems: [Problem]
}

struct Game: Identifiable {
    let id: String, title: String, needed: String
    static let all = [Game(id: "melee", title: "Super Smash Bros. Melee", needed: "USA, version 1.02"),
                      Game(id: "sunshine", title: "Super Mario Sunshine", needed: "USA")]
}

func plainCopy(_ source: URL, to target: URL) throws {
    // Copies names, data and permissions only, as an installer does.
    let files = FileManager.default
    let kind = try source.resourceValues(forKeys: [.isSymbolicLinkKey, .isDirectoryKey])
    if kind.isSymbolicLink == true {
        try files.createSymbolicLink(atPath: target.path, withDestinationPath: files.destinationOfSymbolicLink(atPath: source.path))
    } else if kind.isDirectory == true {
        try files.createDirectory(at: target, withIntermediateDirectories: true)
        for name in try files.contentsOfDirectory(atPath: source.path) {
            try plainCopy(source.appendingPathComponent(name), to: target.appendingPathComponent(name))
        }
    } else {
        try Data(contentsOf: source, options: .alwaysMapped).write(to: target)
        let mode = try files.attributesOfItem(atPath: source.path)[.posixPermissions] as? Int ?? 0o644
        try files.setAttributes([.posixPermissions: mode], ofItemAtPath: target.path)
    }
}

@MainActor final class Installer: ObservableObject {
    enum Step { case choosing, working, done }

    @Published var step = Step.choosing
    @Published var discs: [String: Disc] = [:]
    @Published var problems: [String] = []
    @Published var patch: URL?
    @Published var checking = 0
    @Published var reuse = false
    @Published var failed = false
    @Published var saved = ""      // Where a problem report went.
    @Published var cancelling = false
    @Published var progress = 0.0
    @Published var message = ""
    @Published var timeLeft = ""
    @Published var destination: URL
    @Published var installed: URL?

    static let downloadSize = 246.2, space: Int64 = 6 << 30, discSize: Int64 = 1_459_978_240
    let home: URL
    private let game: URL          // The game app inside this one, or the installed app this one is inside.
    private let insideGame: Bool
    private var tool: Task<URL, Error>?
    private var process: Process?
    private var timer: Timer?
    private var job: [String: Any] = [:]
    private var jobFile: URL?
    private var started = Date()
    private var offset: UInt64 = 0
    private var quitting = false

    init() {
        let arguments = CommandLine.arguments, files = FileManager.default
        if let index = arguments.firstIndex(of: "--home"), arguments.count > index + 1 {
            home = URL(fileURLWithPath: arguments[index + 1], isDirectory: true)
        } else if let chosen = ProcessInfo.processInfo.environment["SMASH_ROYALE_HOME"] {
            home = URL(fileURLWithPath: chosen, isDirectory: true)
        } else {
            home = files.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Smash Royale")
        }
        let packed = Bundle.main.bundleURL.appendingPathComponent("Contents/Resources/Game.app")
        insideGame = !files.fileExists(atPath: packed.path)
        let around = Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        game = insideGame ? around : packed
        let settings = Self.read(home.appendingPathComponent("launcher.json"))
        let data = (settings["installation"] as? String).map { URL(fileURLWithPath: $0) } ?? home.appendingPathComponent("game-data")
        reuse = files.fileExists(atPath: data.appendingPathComponent("player-install.json").path)
        // Update a copy where it already is; otherwise use Applications.
        let applications = URL(fileURLWithPath: "/Applications", isDirectory: true)
        if insideGame {
            destination = around.deletingLastPathComponent()
        } else if let app = settings["app"] as? String, files.fileExists(atPath: app) {
            destination = URL(fileURLWithPath: app).deletingLastPathComponent()
        } else if files.isWritableFile(atPath: applications.path) {
            destination = applications
        } else {
            destination = files.homeDirectoryForCurrentUser.appendingPathComponent("Applications", isDirectory: true)
        }
        prepareTool()
    }

    static func read(_ url: URL) -> [String: Any] {
        guard let data = try? Data(contentsOf: url) else { return [:] }
        return (try? JSONSerialization.jsonObject(with: data) as? [String: Any]) ?? [:]
    }

    /// Unpack the game app once, so nothing but this window runs from the disk image.
    private func prepareTool() {
        let game = self.game, copy = home.appendingPathComponent("setup/Smash Royale.app"), inside = insideGame
        tool = Task.detached(priority: .userInitiated) {
            if !inside {
                try? FileManager.default.removeItem(at: copy.deletingLastPathComponent())
                try FileManager.default.createDirectory(at: copy.deletingLastPathComponent(), withIntermediateDirectories: true)
                try plainCopy(game, to: copy)
            }
            return inside ? game : copy
        }
    }

    nonisolated private static func command(_ app: URL, _ arguments: [String], home: URL) -> Process {
        let process = Process()
        process.executableURL = app.appendingPathComponent("Contents/MacOS/Smash Royale")
        process.arguments = ["--home", home.path] + arguments
        process.standardInput = FileHandle.nullDevice
        process.standardOutput = FileHandle.nullDevice
        process.standardError = FileHandle.nullDevice
        return process
    }

    // MARK: What the player gives us

    func add(_ urls: [URL]) {
        guard step == .choosing, !urls.isEmpty else { return }
        reuse = false; failed = false; problems = []; saved = ""
        let builders = urls.filter { $0.pathExtension.lowercased() == "7z" && $0.lastPathComponent.lowercased().contains("akaneia") }
        if let builder = builders.first { patch = builder }
        let paths = urls.filter { !builders.contains($0) }.map(\.path)
        guard !paths.isEmpty else { return }
        checking += 1
        Task {
            defer { checking -= 1 }
            do {
                let app = try await tool!.value, home = self.home
                let survey = try await Task.detached { () -> Survey in
                    let process = Self.command(app, ["--identify"] + paths, home: home), output = Pipe()
                    process.standardOutput = output
                    try process.run()
                    let data = output.fileHandleForReading.readDataToEndOfFile()
                    process.waitUntilExit()
                    return try JSONDecoder().decode(Survey.self, from: data)
                }.value
                discs.merge(survey.discs) { $1 }
                problems += survey.problems.prefix(3).map { "\($0.name): \($0.message)" }
            } catch {
                fail("Setup couldn’t look at that file. \(error.localizedDescription)")
            }
        }
    }

    func choose() {
        let panel = NSOpenPanel()
        panel.message = "Choose your Melee and Sunshine discs. You can pick both at once."
        panel.canChooseDirectories = true
        panel.allowsMultipleSelection = true
        if panel.runModal() == .OK { add(panel.urls) }
    }

    func choosePatch() {
        let panel = NSOpenPanel()
        panel.message = "Choose Akaneia.Builder.1.0.1.7z"
        panel.allowedContentTypes = [UTType(filenameExtension: "7z")].compactMap { $0 }
        if panel.runModal() == .OK { patch = panel.url }
    }

    func chooseDestination() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.canCreateDirectories = true
        panel.directoryURL = destination
        panel.prompt = "Install here"
        if panel.runModal() == .OK, let url = panel.url { destination = url }
    }

    func drop(_ providers: [NSItemProvider]) -> Bool {
        guard step == .choosing else { return false }
        Task {
            var urls: [URL] = []
            for provider in providers {
                let item = try? await provider.loadItem(forTypeIdentifier: UTType.fileURL.identifier)
                if let data = item as? Data, let url = URL(dataRepresentation: data, relativeTo: nil) { urls.append(url) }
                else if let url = item as? URL { urls.append(url) }
            }
            add(urls)
        }
        return true
    }

    var ready: Bool { reuse || (checking == 0 && Game.all.allSatisfy { discs[$0.id] != nil }) }

    /// The same sum as the import makes, for what has been chosen so far.
    var needed: Int64 {
        if reuse { return 1 << 30 }
        return Self.space + discs.values.filter { $0.format != "iso" }.reduce(0) { $0 + ($1.archive.isEmpty ? 0 : $1.size) + Self.discSize }
    }

    var free: Int64? {
        let folder = FileManager.default.fileExists(atPath: home.path) ? home : home.deletingLastPathComponent()
        return try? folder.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]).volumeAvailableCapacityForImportantUsage
    }

    // MARK: Building the game

    func start() {
        guard step == .choosing, ready else { return }
        step = .working; failed = false; cancelling = false; problems = []; saved = ""
        progress = 0; offset = 0; message = "Starting…"; timeLeft = ""; started = Date()
        Task {
            do {
                let app = try await tool!.value
                let logs = home.appendingPathComponent("logs")
                try FileManager.default.createDirectory(at: logs, withIntermediateDirectories: true)
                let stamp = DateFormatter(); stamp.locale = Locale(identifier: "en_US_POSIX"); stamp.dateFormat = "yyyyMMdd-HHmmss"
                let base = logs.appendingPathComponent("\(stamp.string(from: started))-setup")
                let target = insideGame ? game : destination.appendingPathComponent("Smash Royale.app")
                job = ["task": "install-game", "home": home.path, "reuse": reuse, "template_app": app.path, "target_app": target.path,
                       "melee": discs["melee"]?.path ?? "", "sunshine": discs["sunshine"]?.path ?? "", "patch": patch?.path ?? "",
                       "log": base.appendingPathExtension("log").path, "result": base.appendingPathExtension("result.json").path]
                let file = base.appendingPathExtension("job.json")
                try JSONSerialization.data(withJSONObject: job).write(to: file, options: .atomic)
                jobFile = file
                let child = Self.command(app, ["--worker", file.path], home: home)
                try child.run()
                process = child
                if cancelling { child.terminate() }
                timer = Timer.scheduledTimer(withTimeInterval: 0.2, repeats: true) { _ in Task { @MainActor in self.poll() } }
            } catch {
                step = .choosing
                fail("Setup couldn’t start. \(error.localizedDescription)")
            }
        }
    }

    private func poll() {
        guard let child = process else { return }
        if let file = try? FileHandle(forReadingFrom: URL(fileURLWithPath: job["log"] as! String)) {
            defer { try? file.close() }
            try? file.seek(toOffset: offset)
            let data = (try? file.readToEnd()) ?? Data()
            if let end = data.lastIndex(of: 10) {  // A line may still be half written.
                let lines = data.prefix(through: end), mark = "SMASH_ROYALE_PROGRESS "
                offset += UInt64(lines.count)
                for line in String(decoding: lines, as: UTF8.self).split(separator: "\n") where line.hasPrefix(mark) {
                    guard let row = try? JSONSerialization.jsonObject(with: Data(line.dropFirst(mark.count).utf8)) as? [String: Any] else { continue }
                    progress = row["value"] as? Double ?? progress
                    if !cancelling { message = row["message"] as? String ?? message }
                }
            }
        }
        timeLeft = cancelling ? "" : remaining(Date().timeIntervalSince(started), progress)
        guard !child.isRunning else { return }
        timer?.invalidate(); timer = nil; process = nil
        if let jobFile { try? FileManager.default.removeItem(at: jobFile) }
        let result = Self.read(URL(fileURLWithPath: job["result"] as! String))
        if result["ok"] as? Bool == true, let app = result["app"] as? String {
            installed = URL(fileURLWithPath: app)
            step = .done
            if !insideGame { try? FileManager.default.removeItem(at: home.appendingPathComponent("setup")) }
        } else {
            step = .choosing
            if result["recovery"] as? String == "discs" { reuse = false }
            if !cancelling { fail(result["error"] as? String ?? "Setup stopped unexpectedly. Try again.") }
        }
        cancelling = false
        if quitting { NSApplication.shared.reply(toApplicationShouldTerminate: true) }
    }

    func cancel() {
        guard step == .working, !cancelling else { return }
        cancelling = true
        message = "Cancelling…"
        process?.terminate()  // The worker removes what it has made so far, then ends.
    }

    /// Quitting halfway waits for the worker to clean up after itself.
    func quit() -> NSApplication.TerminateReply {
        guard step == .working else {
            if step == .choosing, !insideGame { try? FileManager.default.removeItem(at: home.appendingPathComponent("setup")) }
            return .terminateNow
        }
        quitting = true
        cancel()
        return .terminateLater
    }

    func reveal() {
        if let installed { NSWorkspace.shared.activateFileViewerSelecting([installed]) }
    }

    func play() {
        if let installed { NSWorkspace.shared.open(installed) }
        NSApplication.shared.terminate(nil)
    }

    private func fail(_ text: String) {
        failed = true
        problems = [text]
    }

    func saveReport() {
        let name = "Smash Royale problem report.zip"
        let panel = NSSavePanel()
        panel.nameFieldStringValue = name
        guard panel.runModal() == .OK, let target = panel.url else { return }
        Task {
            guard let app = try? await tool!.value else { return }
            let process = Self.command(app, ["--report", target.path], home: home)
            try? process.run()
            await Task.detached { process.waitUntilExit() }.value
            guard process.terminationStatus == 0 else { return fail("The report couldn’t be saved.") }
            saved = "Saved. The report has logs and computer details, no game files. Attach it to a new issue on the Smash Royale GitHub page."
            NSWorkspace.shared.activateFileViewerSelecting([target])
        }
    }

    func uninstall() {
        guard step != .working else { return }
        let alert = NSAlert()
        alert.messageText = "Move Smash Royale and its game files to the Trash?"
        alert.informativeText = "This includes your settings. Your own disc images are not touched."
        alert.addButton(withTitle: "Move to Trash").hasDestructiveAction = true
        alert.addButton(withTitle: "Cancel")
        guard alert.runModal() == .alertFirstButtonReturn else { return }
        let app = Self.read(home.appendingPathComponent("launcher.json"))["app"] as? String
        for path in [app, home.path].compactMap({ $0 }) where FileManager.default.fileExists(atPath: path) {
            do { try FileManager.default.trashItem(at: URL(fileURLWithPath: path), resultingItemURL: nil) }
            catch { return fail(error.localizedDescription) }
        }
        NSApplication.shared.terminate(nil)
    }
}

func remaining(_ elapsed: Double, _ value: Double) -> String {
    guard elapsed >= 15, value >= 6 else { return "" }
    let minutes = elapsed * (100 - value) / value / 60
    return minutes < 1 ? "Less than a minute left" : minutes < 1.75 ? "About a minute left" : "About \(Int(minutes.rounded())) minutes left"
}

// MARK: - The window

struct Picture: View {
    let name: String, size: CGFloat
    static let folder = Bundle.main.resourceURL?.appendingPathComponent("setup")
    var body: some View {
        let image = NSImage(size: NSSize(width: size, height: size))
        for scale in [1, 2] {
            let file = Self.folder?.appendingPathComponent("\(name)-\(Int(size) * scale).png")
            if let file, let data = try? Data(contentsOf: file), let picture = NSBitmapImageRep(data: data) {
                picture.size = image.size
                image.addRepresentation(picture)
            }
        }
        return Image(nsImage: image).accessibilityHidden(true)
    }
}

struct DiscTile: View {
    let game: Game, disc: Disc?, checking: Bool, choose: () -> Void
    var body: some View {
        VStack(spacing: 0) {
            Picture(name: disc == nil ? "empty" : game.id, size: 84)
            Text(game.title).font(.headline).padding(.top, 10)
            Text(disc?.name ?? (checking ? "Checking…" : game.needed))
                .font(.callout).foregroundStyle(.secondary).lineLimit(2).multilineTextAlignment(.center)
                .frame(height: 36, alignment: .top).padding(.top, 3)
            Button("Choose…", action: choose).padding(.top, 4)
        }
        .frame(maxWidth: .infinity).padding(16)
        .background(RoundedRectangle(cornerRadius: 12).fill(Color(nsColor: .controlBackgroundColor)))
        .overlay(RoundedRectangle(cornerRadius: 12).strokeBorder(Color(nsColor: .separatorColor)))
    }
}

struct Sign: View {
    let text: String
    var body: some View { Text(text).font(.system(size: 28, weight: .light)).foregroundStyle(.secondary) }
}

struct SetupView: View {
    @ObservedObject var model: Installer
    @State private var targeted = false

    var lead: String {
        switch model.step {
        case .choosing: model.reuse ? "Your game files are already on this Mac." : "Drop your two GameCube discs anywhere in this window."
        case .working: "Building your game. You can keep using your Mac."
        case .done: "Ready to play. It’s in your \(model.installed?.deletingLastPathComponent().lastPathComponent ?? "Applications") folder."
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            HStack(spacing: 14) {
                Picture(name: "coin", size: 48)
                VStack(alignment: .leading, spacing: 2) {
                    Text("Smash Royale").font(.system(size: 24, weight: .bold))
                    Text(lead).foregroundStyle(.secondary)
                }
            }
            switch model.step {
            case .choosing: choosing
            case .working: working
            case .done: mix(finished: true).padding(.vertical, 18)
            }
            Divider()
            footer
        }
        .padding(28).frame(width: 600)
        .background(targeted ? Color.accentColor.opacity(0.08) : .clear)
        .onDrop(of: [UTType.fileURL.identifier], isTargeted: $targeted, perform: model.drop)
    }

    func mix(finished: Bool) -> some View {
        HStack(spacing: 22) {
            Picture(name: "melee", size: 84)
            Sign(text: "+")
            Picture(name: "sunshine", size: 84)
            if finished {
                Sign(text: "=")
                Picture(name: "coin", size: 84)
            }
        }.frame(maxWidth: .infinity)
    }

    @ViewBuilder var choosing: some View {
        if !model.reuse {
            HStack(spacing: 14) {
                DiscTile(game: Game.all[0], disc: model.discs["melee"], checking: model.checking > 0, choose: model.choose)
                Sign(text: "+")
                DiscTile(game: Game.all[1], disc: model.discs["sunshine"], checking: model.checking > 0, choose: model.choose)
            }
        }
        if !model.problems.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text(model.problems.joined(separator: "\n")).foregroundStyle(.red).fixedSize(horizontal: false, vertical: true).textSelection(.enabled)
                if model.failed { Button("Save problem report…", action: model.saveReport) }
            }
        }
        if !model.saved.isEmpty {
            Text(model.saved).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
        }
        VStack(alignment: .leading, spacing: 6) {
            if model.reuse && !model.failed && model.saved.isEmpty {
                HStack(spacing: 6) {
                    Text("Is something wrong with the game?").foregroundStyle(.secondary)
                    Button("Save problem report…", action: model.saveReport).buttonStyle(.link)
                }
            }
            if !model.reuse {
                HStack(spacing: 6) {
                    if let patch = model.patch {
                        Text("Using \(patch.lastPathComponent).").foregroundStyle(.secondary)
                        Button("Change…", action: model.choosePatch).buttonStyle(.link)
                    } else {
                        Text("Setup also downloads Akaneia, a free fan expansion (\(Int(Installer.downloadSize)) MB).").foregroundStyle(.secondary)
                        Button("I already have it…", action: model.choosePatch).buttonStyle(.link)
                    }
                }
            }
            HStack(spacing: 6) {
                Text("Installs in \(model.destination.lastPathComponent).").foregroundStyle(.secondary)
                Button("Change…", action: model.chooseDestination).buttonStyle(.link)
            }
        }.font(.callout)
    }

    var working: some View {
        VStack(alignment: .leading, spacing: 0) {
            mix(finished: false).padding(.top, 6).padding(.bottom, 22)
            Text(model.message)
            ProgressView(value: model.progress, total: 100).padding(.vertical, 6)
            Text(model.timeLeft.isEmpty ? " " : model.timeLeft).font(.callout).foregroundStyle(.secondary)
        }
    }

    var footer: some View {
        HStack {
            switch model.step {
            case .choosing:
                if let free = model.free {
                    Text("Needs \((model.needed + 999_999_999) / 1_000_000_000) GB free. You have \(free / 1_000_000_000) GB.")
                        .font(.callout).foregroundStyle(free < model.needed ? Color.red : .secondary)
                }
                Spacer()
                if model.reuse { Button("Use other discs…") { model.reuse = false } }
                Button(model.reuse ? "Update" : "Install", action: model.start)
                    .buttonStyle(.borderedProminent).keyboardShortcut(.defaultAction).disabled(!model.ready)
            case .working:
                Text("Nothing from your discs is uploaded.").font(.callout).foregroundStyle(.secondary)
                Spacer()
                Button("Cancel", action: model.cancel).disabled(model.cancelling).keyboardShortcut(.cancelAction)
            case .done:
                Text("You can delete Setup. Keep your discs.").font(.callout).foregroundStyle(.secondary)
                Spacer()
                Button("Show in Finder", action: model.reveal)
                Button("Play", action: model.play)
                    .buttonStyle(.borderedProminent).keyboardShortcut(.defaultAction)
            }
        }.controlSize(.large)
    }
}

#if !SNAPSHOT
final class SetupDelegate: NSObject, NSApplicationDelegate {
    static let model = MainActor.assumeIsolated { Installer() }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply { MainActor.assumeIsolated { Self.model.quit() } }
}

@main struct SetupApp: App {
    @NSApplicationDelegateAdaptor(SetupDelegate.self) private var delegate
    var body: some Scene {
        Window("Smash Royale Setup", id: "setup") { SetupView(model: SetupDelegate.model) }
            .windowResizability(.contentSize)
            .commands {
                CommandGroup(replacing: .newItem) {}
                CommandGroup(after: .appInfo) { Button("Uninstall Smash Royale…") { SetupDelegate.model.uninstall() } }
                CommandGroup(replacing: .help) {
                    if let page = Bundle.main.object(forInfoDictionaryKey: "HelpPage") as? String, let url = URL(string: page) {
                        Link("Smash Royale Help", destination: url)
                    }
                }
            }
    }
}
#endif
