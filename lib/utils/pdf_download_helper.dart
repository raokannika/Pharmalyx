import 'dart:typed_data';
import 'pdf_download_stub.dart'
    if (dart.library.html) 'pdf_download_web.dart';

Future<void> downloadPdfForWeb(Uint8List bytes, String filename) async {
  await saveAndDownloadPdf(bytes, filename);
}
