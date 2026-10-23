import 'session_storage_stub.dart'
    if (dart.library.html) 'session_storage_web.dart';

abstract class SessionStorage {
  String? getItem(String key);
  void setItem(String key, String value);
  void removeItem(String key);
  void clear();

  factory SessionStorage() => DefaultSessionStorage();
}

class DefaultSessionStorage implements SessionStorage {
  final PlatformSessionStorage _platform = PlatformSessionStorage();

  @override
  String? getItem(String key) => _platform.getItem(key);

  @override
  void setItem(String key, String value) => _platform.setItem(key, value);

  @override
  void removeItem(String key) => _platform.removeItem(key);

  @override
  void clear() => _platform.clear();
}
