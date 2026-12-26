#!/usr/bin/env python3
"""Assemble the OpenHarmony .NET provider SDK Bundle ZIP for XEngine import.

Produces a ZIP matching XEngine's HarmonyOSSdkBundleImporter contract:
  release-manifest.json   (root; NOT listed in files[])
  SHA256SUMS
  sbom.spdx.json
  schemas/sdk-catalog.json
  templates/stage-player/<27 files>
  licenses/LICENSE.txt
  feed/<6 nupkg>

Every non-manifest entry is declared in release-manifest.json files[] with exact
length + lowercase sha256; the 6 feed/*.nupkg are also declared in packages[].
The importer independently recomputes every hash, so the manifest must be exact.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

VERSION = "11.0.1-ohos.1-preview.1"
RELEASE_ID = "2026.12"
OHOS = Path(r"D:\Engine\OHOS")

CAPABILITIES = ["playerPublish", "stageProject", "hapBuild", "hapVerify", "appBuild", "hdcDeploy"]

HAPTOOLING = OHOS / "OpenHarmony.NET.HapTooling"
RUNTIME_LICENSE = OHOS / "runtime/LICENSE.TXT"  # MIT .NET runtime license as representative


def build_packages(version: str) -> list[tuple[str, Path]]:
    # The 6 required packages, in feed/<id>.<version>.nupkg form.
    return [
        ("OpenHarmony.NET.Runtime.NativeAot.arm64-v8a", OHOS / f"OpenHarmony.NET.Player.Sdk/feed/OpenHarmony.NET.Runtime.NativeAot.arm64-v8a.{version}.nupkg"),
        ("OpenHarmony.NET.Runtime.NativeAot.x86_64",   OHOS / f"OpenHarmony.NET.Player.Sdk/feed/OpenHarmony.NET.Runtime.NativeAot.x86_64.{version}.nupkg"),
        ("OpenHarmony.NET.PublishAotCross",            OHOS / f"OpenHarmony.NET.Player.Sdk/feed/OpenHarmony.NET.PublishAotCross.{version}.nupkg"),
        ("OpenHarmony.NDK.Bindings",                   OHOS / f"OpenHarmony.NET.Player.Sdk/feed/OpenHarmony.NDK.Bindings.{version}.nupkg"),
        ("OpenHarmony.NET.Player.Sdk",                 OHOS / f"OpenHarmony.NET.Player.Sdk/feed/OpenHarmony.NET.Player.Sdk.{version}.nupkg"),
        ("OpenHarmony.NET.HapTooling",                 OHOS / f"OpenHarmony.NET.HapTooling/bin/Release/OpenHarmony.NET.HapTooling.{version}.nupkg"),
    ]


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Assemble the OpenHarmony .NET provider SDK Bundle ZIP for XEngine import.")
    parser.add_argument("--version", default=VERSION, help=f"Unified NuGet package version (default: {VERSION})")
    parser.add_argument("--release-id", default=RELEASE_ID, help=f"Bundle release identifier (default: {RELEASE_ID})")
    return parser.parse_args(argv)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    version = args.version
    release_id = args.release_id
    out_zip = OHOS / f"OpenHarmony.NET.XEngineSdk-{version}.zip"
    packages = build_packages(version)

    # Validate all sources exist.
    for pkg_id, src in packages:
        if not src.is_file():
            print(f"ERROR: missing package source for {pkg_id}: {src}", file=sys.stderr)
            return 1
    if not (HAPTOOLING / "templates/stage-player").is_dir():
        print("ERROR: HapTooling templates/stage-player missing", file=sys.stderr)
        return 1
    if not (HAPTOOLING / "schemas/sdk-catalog.json").is_file():
        print("ERROR: HapTooling schemas/sdk-catalog.json missing", file=sys.stderr)
        return 1

    stage = Path(tempfile.mkdtemp(prefix="ohos-bundle-"))
    feed = stage / "feed"
    feed.mkdir(parents=True)
    schemas = stage / "schemas"
    schemas.mkdir()
    templates = stage / "templates/stage-player"
    templates.mkdir(parents=True)
    licenses = stage / "licenses"
    licenses.mkdir()

    # Collect every file we will ship, as (zip_entry_name, source_path).
    entries: list[tuple[str, Path]] = []

    # feed/*.nupkg — entry name must be feed/<id>.<version>.nupkg (exact, importer :287-292).
    for pkg_id, src in packages:
        entry_name = f"feed/{pkg_id}.{version}.nupkg"
        dest = stage / entry_name
        shutil.copyfile(src, dest)
        entries.append((entry_name, dest))

    # schemas/sdk-catalog.json
    shutil.copyfile(HAPTOOLING / "schemas/sdk-catalog.json", schemas / "sdk-catalog.json")
    entries.append(("schemas/sdk-catalog.json", schemas / "sdk-catalog.json"))

    # templates/stage-player/** (relative, forward-slash)
    tpl_root = HAPTOOLING / "templates/stage-player"
    for src in sorted(tpl_root.rglob("*")):
        if src.is_file():
            rel = src.relative_to(tpl_root).as_posix()
            dest = templates / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            entries.append((f"templates/stage-player/{rel}", dest))

    # licenses/LICENSE.txt
    shutil.copyfile(RUNTIME_LICENSE, licenses / "LICENSE.txt")
    entries.append(("licenses/LICENSE.txt", licenses / "LICENSE.txt"))

    # Compute length + sha256 for every entry, build files[] sorted by path.
    file_records = []
    sha_lines = []
    for entry_name, path in sorted(entries, key=lambda e: e[0]):
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        file_records.append({"path": entry_name, "length": len(data), "sha256": digest})
        sha_lines.append(f"{digest}  {entry_name}")

    # SHA256SUMS (the file, in sorted order)
    sha256sums_content = "\n".join(sha_lines) + "\n"
    (stage / "SHA256SUMS").write_bytes(sha256sums_content.encode("utf-8"))
    sha256sums_data = (stage / "SHA256SUMS").read_bytes()
    file_records.append({"path": "SHA256SUMS", "length": len(sha256sums_data),
                         "sha256": hashlib.sha256(sha256sums_data).hexdigest()})

    # sbom.spdx.json — minimal SPDX 2.3 document describing the 6 packages.
    sbom = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": f"OpenHarmony.NET provider SDK {version}",
        "documentNamespace": f"https://flameskydexive/OpenHarmonyDotnet/spdx/{release_id}-{version}",
        "creationInfo": {"creators": ["Tool: assemble_bundle.py"], "created": "2026-12-26T00:00:00Z"},
        "packages": [
            {"name": pkg_id, "SPDXID": f"SPDXRef-PKG{i}", "versionInfo": version,
             "licenseConcluded": "MIT", "licenseDeclared": "MIT",
             "downloadLocation": f"feed/{pkg_id}.{version}.nupkg",
             "filesAnalyzed": False}
            for i, (pkg_id, _) in enumerate(packages)
        ],
    }
    sbom_content = json.dumps(sbom, indent=2) + "\n"
    (stage / "sbom.spdx.json").write_bytes(sbom_content.encode("utf-8"))
    sbom_data = (stage / "sbom.spdx.json").read_bytes()
    file_records.append({"path": "sbom.spdx.json", "length": len(sbom_data),
                         "sha256": hashlib.sha256(sbom_data).hexdigest()})

    # Re-sort files[] by path (SHA256SUMS and sbom.spdx.json now mixed in).
    file_records.sort(key=lambda r: r["path"])

    # packages[] — one per nupkg, sha256 must equal the matching files[] entry's sha256.
    pkg_records = []
    for pkg_id, _ in packages:
        entry_name = f"feed/{pkg_id}.{version}.nupkg"
        matching = next(f for f in file_records if f["path"] == entry_name)
        pkg_records.append({"id": pkg_id, "version": version, "path": entry_name,
                            "sha256": matching["sha256"]})
    pkg_records.sort(key=lambda r: r["id"])

    # release-manifest.json — root entry, NOT in files[].
    manifest = {
        "schemaVersion": 1,
        "releaseId": release_id,
        "packageVersion": version,
        "capabilities": CAPABILITIES,
        "files": file_records,
        "packages": pkg_records,
    }
    manifest_content = json.dumps(manifest, indent=2) + "\n"
    (stage / "release-manifest.json").write_bytes(manifest_content.encode("utf-8"))

    # Build the ZIP. release-manifest.json at root; all entries use forward slashes,
    # no leading slash, exactly matching the files[] set (plus the manifest).
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(stage / "release-manifest.json", "release-manifest.json")
        for rec in file_records:
            zf.write(stage / rec["path"], rec["path"])

    # Report.
    print(f"Wrote {out_zip}")
    print(f"  files declared: {len(file_records)}")
    print(f"  packages: {len(pkg_records)}")
    # Print the manifest for inspection.
    print("\n--- release-manifest.json (packages) ---")
    for p in pkg_records:
        print(f"  {p['id']}  sha256={p['sha256'][:12]}...  ({next(f for f in file_records if f['path']==p['path'])['length']} bytes)")

    shutil.rmtree(stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
