import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:path_provider/path_provider.dart';
import 'package:open_filex/open_filex.dart';
import 'text_download_stub.dart'
    if (dart.library.html) 'text_download_web.dart';

/// Helper to download or save text-based files (.csv, .bib, .md, .txt) across Web and Native platforms.
Future<String> downloadTextFile({
  required String content,
  required String filename,
  String mimeType = 'text/plain;charset=utf-8',
}) async {
  if (kIsWeb) {
    await saveAndDownloadTextWeb(content, filename, mimeType: mimeType);
    return filename;
  } else {
    final dir = await getApplicationDocumentsDirectory();
    final file = File('${dir.path}/$filename');
    await file.writeAsString(content);
    try {
      await OpenFilex.open(file.path);
    } catch (_) {
      // Ignored if system has no default handler for extension
    }
    return file.path;
  }
}
