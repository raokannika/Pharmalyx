// ignore_for_file: avoid_web_libraries_in_flutter, deprecated_member_use
import 'dart:html' as html;

/// Browser local-storage session adapter for Flutter Web.
class PlatformSessionStorage {
  String? getItem(String key) {
    try {
      return html.window.localStorage[key];
    } catch (_) {
      return null;
    }
  }

  void setItem(String key, String value) {
    try {
      html.window.localStorage[key] = value;
    } catch (_) {}
  }

  void removeItem(String key) {
    try {
      html.window.localStorage.remove(key);
    } catch (_) {}
  }

  void clear() {
    try {
      html.window.localStorage.remove('pharmalyx_auth_token');
      html.window.localStorage.remove('pharmalyx_user');
      html.window.localStorage.remove('pharmalyx_active_session_id');
      html.window.localStorage.remove('pharmalyx_pending_redirect');
      html.window.localStorage.remove('pharmalyx_pending_session_id');
    } catch (_) {}
  }
}
