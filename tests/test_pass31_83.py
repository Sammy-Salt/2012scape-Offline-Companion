#!/usr/bin/env python3
"""PASS31.83 gate: the Android app reads .gz data under the extensionless name AGP stores."""
from pathlib import Path
R = Path(__file__).resolve().parents[1]
ds = (R / "site/js/core/data-service.js").read_text(encoding="utf-8")
assert "Capacitor?.isNativePlatform?.()" in ds and "path.slice(0,-3)" in ds
wf = (R / ".github/workflows/build-android-app.yml").read_text()
assert "relationships/items/1357.json" in wf
assert (R / "docs/history/PASS31.83_ANDROID_GZ_DATA_FIX_2026-11-29.md").exists()
print("PASS31.83 gate: native gz data path, errors=0")
