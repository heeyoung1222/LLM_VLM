import Foundation

// Contains connection origins only: credentials remain in the signed extension.
enum SharedRelaySettings {
    static let canonicalGroup = "group.org.phoneguide.capture"
    enum Origin: String, Equatable { case runtime, bundled }
    struct Snapshot {
        let baseURL: URL
        let revision: String
        let origin: Origin
    }
    enum SettingsError: Error {
        case invalidGroup, unavailableContainer, invalidURL, invalidConfiguration
    }
    private struct Configuration: Codable {
        let version: Int
        let baseURL: String
        let revision: String
    }
    private struct Acknowledgement: Codable { let revision: String }

    static func validatedBaseURL(_ raw: String) throws -> URL {
        guard raw == raw.trimmingCharacters(in: .whitespacesAndNewlines),
              let parts = URLComponents(string: raw), parts.scheme == "https",
              let host = parts.host, !host.isEmpty,
              parts.user == nil, parts.password == nil,
              parts.query == nil, parts.fragment == nil,
              parts.path.isEmpty || parts.path == "/",
              let url = parts.url else { throw SettingsError.invalidURL }
        return url
    }

    static func resolvedGroupID(_ info: [String: Any]) throws -> String {
        // AltStore rewrites the group entitlement and records its replacement here.
        guard let mapped = info["ALTAppGroups"] else { return canonicalGroup }
        guard let groups = mapped as? [String], groups.count == 1,
              let group = groups.first else { throw SettingsError.invalidGroup }
        if group == canonicalGroup { return group }
        let prefix = canonicalGroup + "."
        guard group.hasPrefix(prefix) else { throw SettingsError.invalidGroup }
        let suffix = String(group.dropFirst(prefix.count))
        guard suffix.count == 10,
              suffix.unicodeScalars.allSatisfy({ (65...90).contains($0.value) || (48...57).contains($0.value) })
        else { throw SettingsError.invalidGroup }
        return group
    }

    static func availability(bundle: Bundle = .main) throws -> URL {
        let group = try resolvedGroupID(bundle.infoDictionary ?? [:])
        guard let directory = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: group)
        else { throw SettingsError.unavailableContainer }
        return directory
    }

    static func load(bundle: Bundle = .main, bundledConfiguration: Bundle? = nil) throws -> Snapshot {
        let directory = try availability(bundle: bundle)
        let file = directory.appendingPathComponent("relay-connection.json")
        if FileManager.default.fileExists(atPath: file.path) {
            let config = try JSONDecoder().decode(Configuration.self, from: Data(contentsOf: file))
            guard config.version == 1, UUID(uuidString: config.revision) != nil else {
                throw SettingsError.invalidConfiguration
            }
            return Snapshot(baseURL: try validatedBaseURL(config.baseURL), revision: config.revision, origin: .runtime)
        }
        let fallbackBundle = bundledConfiguration ?? bundle
        let base = try bundledBaseURL(info: fallbackBundle.infoDictionary ?? [:])
        return Snapshot(baseURL: base, revision: "bundled", origin: .bundled)
    }

    static func bundledBaseURL(info: [String: Any]) throws -> URL {
        guard let raw = info["RelayFrameURL"] as? String,
              let frameURL = URL(string: raw), frameURL.lastPathComponent == "frame" else {
            throw SettingsError.invalidConfiguration
        }
        // Only the fallback URL comes from an embedded extension. Container identity
        // always comes from the caller process's bundle passed to availability.
        return try validatedBaseURL(frameURL.deletingLastPathComponent().absoluteString)
    }

    @discardableResult
    static func save(baseURL raw: String, bundle: Bundle = .main, bundledConfiguration: Bundle? = nil) throws -> Snapshot {
        let url = try validatedBaseURL(raw)
        let directory = try availability(bundle: bundle)
        let revision = UUID().uuidString
        let config = Configuration(version: 1, baseURL: url.absoluteString, revision: revision)
        try JSONEncoder().encode(config).write(to: directory.appendingPathComponent("relay-connection.json"), options: .atomic)
        let saved = try load(bundle: bundle, bundledConfiguration: bundledConfiguration)
        guard saved.revision == revision, saved.baseURL == url else { throw SettingsError.invalidConfiguration }
        return saved
    }

    static func acknowledge(_ snapshot: Snapshot, bundle: Bundle = .main) throws {
        let directory = try availability(bundle: bundle)
        try JSONEncoder().encode(Acknowledgement(revision: snapshot.revision)).write(
            to: directory.appendingPathComponent("relay-extension-ack.json"), options: .atomic)
    }

    static func readAcknowledgement(bundle: Bundle = .main) throws -> String? {
        let directory = try availability(bundle: bundle)
        let file = directory.appendingPathComponent("relay-extension-ack.json")
        guard FileManager.default.fileExists(atPath: file.path) else { return nil }
        let revision = try JSONDecoder().decode(Acknowledgement.self, from: Data(contentsOf: file)).revision
        guard revision == "bundled" || UUID(uuidString: revision) != nil else { throw SettingsError.invalidConfiguration }
        return revision
    }
}
