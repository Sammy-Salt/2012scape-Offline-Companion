# PASS31.83 – Android app: bundled .gz data 404

- Symptom (app 1.2.0): item pages showed "Compressed data request failed: relationships/items/<id>.json.gz (404)".
- Cause: the Android Gradle plugin stores `.gz` assets decompressed and without the `.gz` extension, so `*.json.gz` did not exist in the APK (the 3,260 files were present as `*.json`).
- Fix: `fetchGzipJson` in `site/js/core/data-service.js` requests the extensionless name and parses plain JSON when `Capacitor.isNativePlatform()`. The web build is unchanged.
- Verification: emulator run with `debug_web=true` loads `item.html?id=1357` and shows "Adamant axe"; the build now also lists the APK entry for item 1357 and requires over 500 relationship item files.
- Released as app version 1.2.1 (code 4).
