#!/usr/bin/env python3
"""Put the licence and cheat sheet inside the VIBE FM firmware zip.

Run after the SDK build. The script finds the app's firmware.json under
firmware/, reads its id, and rebuilds sdk/build/<id>.zip (or build/<id>.zip
for the little-drummer SDK root) with these extra files:

  LICENSE                 the app's open-source licence
  THIRD-PARTY-NOTICES.md  credits for vendored code and sounds
  <id>.cheat.html         the one-page control guide
  licenses/...            the full third-party licence / NOTICE texts

The wasm, manifest, icon and Editor page produced by the SDK are kept as-is.
"""
import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_PARTS = {".git", "__pycache__", "node_modules", "build", "out", "out-441-final",
              "out-sounds", "out-sounds-441", "out-sounds-48", "downloads", "test-media",
              "test-out", "_mda-reference"}


def main():
    manifests = sorted(p for p in (ROOT / "firmware").glob("*/firmware.json") if p.is_file())
    if not manifests:
        sys.exit("no firmware/*/firmware.json found")
    manifest = manifests[0]
    data = json.loads(manifest.read_text(encoding="utf-8"))
    fid = data.get("id") or manifest.parent.name
    app = ROOT.name  # the cheat sheet is named after the repository/app, not always the firmware id

    candidates = [ROOT / "sdk" / "build" / f"{fid}.zip", ROOT / "build" / f"{fid}.zip"]
    zip_path = next((p for p in candidates if p.is_file()), None)
    if zip_path is None:
        sys.exit("no built zip found (looked in sdk/build and build)")

    with zipfile.ZipFile(zip_path) as zin:
        entries = [(info, zin.read(info.filename)) for info in zin.infolist()]

    extra = {}

    def add(path, name):
        if path.is_file():
            extra[name] = path.read_bytes()

    add(ROOT / "LICENSE", "LICENSE")
    add(ROOT / "THIRD-PARTY-NOTICES.md", "THIRD-PARTY-NOTICES.md")
    cheat = ROOT / f"{app}.cheat.html"
    if not cheat.is_file():
        cheat = ROOT / f"{fid}.cheat.html"
    add(cheat, f"{fid}.cheat.html")

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.relative_to(ROOT).parts[:-1]):
            continue
        name = path.name
        if not (name.startswith("LICENSE") or name.startswith("LICENCE") or name.startswith("NOTICE")):
            continue
        if path == ROOT / "LICENSE":
            continue
        add(path, "licenses/" + path.relative_to(ROOT).as_posix())

    for name in ("LICENSE", "NOTICE", "LICENSE-FONTS"):
        add(ROOT / "sdk" / name, "licenses/sdk/" + name)

    if not extra:
        sys.exit("no licence files found to add")

    tmp = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, payload in entries:
            if info.filename not in extra:
                zout.writestr(info, payload)
        for name in sorted(extra):
            zout.writestr(name, extra[name])
    os.replace(tmp, zip_path)

    print("packaged licences in", zip_path.relative_to(ROOT).as_posix())
    for name in sorted(extra):
        print("  +", name)


if __name__ == "__main__":
    main()
