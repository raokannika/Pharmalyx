/// In-memory session storage adapter for non-web environments (e.g. Flutter tests, desktop, mobile VM).
class PlatformSessionStorage {
  static final Map<String, String> _store = {};

  String? getItem(String key) => _store[key];

  void setItem(String key, String value) {
    _store[key] = value;
  }

  void removeItem(String key) {
    _store.remove(key);
  }

  void clear() {
    _store.clear();
  }

  /// Test helper to reset stored items
  static void resetStore() {
    _store.clear();
  }
}
