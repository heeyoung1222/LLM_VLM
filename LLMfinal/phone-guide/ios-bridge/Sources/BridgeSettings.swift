// SPDX-License-Identifier: AGPL-3.0-or-later
import Foundation
import Security

enum BridgeSettings {
    private static let account = "bridge-bearer"
    private static let service = "org.phoneguide.bridge"
    private static var query: [String: Any] {
        [kSecClass as String:kSecClassGenericPassword, kSecAttrService as String:service,
         kSecAttrAccount as String:account]
    }
    static func token() -> String {
        var q = query; q[kSecReturnData as String] = true
        var data: CFTypeRef?
        guard SecItemCopyMatching(q as CFDictionary, &data) == errSecSuccess,
              let value = data as? Data else { return "" }
        return String(data:value, encoding:.utf8) ?? ""
    }
    static func save(token: String) -> Bool {
        let attrs: [String:Any] = [kSecValueData as String:Data(token.utf8),
            kSecAttrAccessible as String:kSecAttrAccessibleWhenUnlockedThisDeviceOnly]
        let result = SecItemUpdate(query as CFDictionary, attrs as CFDictionary)
        if result == errSecItemNotFound {
            var q = query; attrs.forEach { q[$0.key] = $0.value }
            return SecItemAdd(q as CFDictionary,nil) == errSecSuccess
        }
        return result == errSecSuccess
    }
}
