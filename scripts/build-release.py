#!/usr/bin/env python3
"""Select changed faces and build validated Watch Face Push releases."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FACE_INPUTS = ("watchface.xml", "face.yaml", "strings.xml", "preview.png", "assets/")
GRADLE_INPUTS = (
    "build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew",
    "gradle/",
)
FACE_BUILD_INPUTS = (*GRADLE_INPUTS, "watchface/", "scripts/prepare-face-apk.py")


def run(*command):
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if completed.returncode:
        raise RuntimeError(f"{' '.join(map(str, command))}\n{completed.stdout}\n{completed.stderr}")
    return completed.stdout + completed.stderr


def metadata(file):
    text = file.read_text()
    return {
        key: re.search(rf"^{key}:\s*(.+?)\s*$", text, re.MULTILINE).group(1).strip("'\"")
        for key in ("id", "name", "status")
    }


def discover_faces():
    faces = {}
    for xml in sorted((ROOT / "faces").glob("*/watchface.xml")):
        face = metadata(xml.parent / "face.yaml")
        slug = face["id"]
        if slug != xml.parent.name or not re.fullmatch(r"[a-z][a-z0-9-]*", slug):
            raise ValueError(f"Invalid face id: {slug}")
        faces[slug] = face
    return faces


def release_commit(tag):
    catalog = json.loads(subprocess.check_output(
        ["gh", "release", "download", tag, "--pattern", "catalog.json", "--output", "-"],
        cwd=ROOT, text=True,
    ))
    commit = catalog.get("commitSha")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError(f"Release {tag} has an invalid catalog commit SHA")
    if subprocess.run(
        ["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=ROOT, stderr=subprocess.DEVNULL
    ).returncode:
        run("git", "fetch", "--no-tags", "origin", commit)
    return commit


def published_baselines(promoted, releases):
    remaining = set(promoted)
    face_bases = {}
    companion_base = None
    for release in sorted(releases, key=lambda release: int(release["tag"].split(".")[-1]), reverse=True):
        tag = release["tag"]
        version = tag.split(".")[-1]
        assets = set(release["assets"])
        shipped_faces = {slug for slug in remaining if f"{slug}-{version}.apk" in assets}
        shipped_companions = companion_base is None and {"phone-debug.apk", "watch-debug.apk"} <= assets
        if shipped_faces or shipped_companions:
            commit = release_commit(tag)
            face_bases.update(dict.fromkeys(shipped_faces, commit))
            remaining -= shipped_faces
            if shipped_companions:
                companion_base = commit
        if not remaining and companion_base is not None:
            break
    return face_bases, companion_base


def inputs_changed(base, *paths):
    if base is None:
        return True
    result = subprocess.run(
        ["git", "diff", "--quiet", "--no-ext-diff", base, "HEAD", "--", *paths], cwd=ROOT
    )
    if result.returncode > 1 or result.returncode < 0:
        result.check_returncode()
    return result.returncode == 1


def release_plan(faces, releases):
    promoted = [slug for slug, face in faces.items() if face["status"] == "promoted"]
    face_bases, companion_base = published_baselines(promoted, releases)
    return {
        "faces": [
            slug for slug in promoted
            if inputs_changed(
                face_bases.get(slug), *FACE_BUILD_INPUTS,
                *(f"faces/{slug}/{path}" for path in FACE_INPUTS),
            )
        ],
        "companions": inputs_changed(companion_base, "apps/", *GRADLE_INPUTS),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true", help="List changed release targets as JSON.")
    parser.add_argument("--releases", type=Path, help="Published releases and their asset names, for --plan.")
    parser.add_argument("--faces", nargs="*", help="Promoted faces to package. An empty list builds a companion-only catalog.")
    parser.add_argument("--validator", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "dist-release")
    args = parser.parse_args()
    discovered = discover_faces()
    if args.plan:
        releases = json.loads(args.releases.read_text()) if args.releases else []
        print(json.dumps(release_plan(discovered, releases)))
        return

    promoted = {slug for slug, face in discovered.items() if face["status"] == "promoted"}
    if args.faces is None and not promoted:
        raise ValueError("No promoted faces with canonical XML")
    selected = promoted if args.faces is None else set(args.faces)
    if selected - promoted:
        raise ValueError(f"Not promoted: {', '.join(sorted(selected - promoted))}")
    validator = args.validator.resolve() if args.validator else None
    if selected and (validator is None or not validator.is_file()):
        raise ValueError(f"Missing official Watch Face Push validator: {validator}")
    if not os.environ.get("WATCHES_KEYSTORE"):
        raise ValueError("A stable signing key is required for published watch faces")
    output = args.output.resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    version = int(os.environ["GITHUB_RUN_NUMBER"])
    faces = []
    for slug in sorted(selected):
        face = discovered[slug]
        run("./gradlew", ":watchface:assembleDebug", f"-PfaceSlug={slug}")
        source = ROOT / "watchface/build/outputs/apk/debug/watchface-debug.apk"
        filename = f"{slug}-{version}.apk"
        target = output / filename
        run(sys.executable, "scripts/prepare-face-apk.py", source, target)
        package_name = f"com.patrickauld.watches.companion.watchfacepush.{slug.replace('-', '_')}"
        result = run("java", "-jar", str(validator), f"--apk_path={target}",
                     "--package_name=com.patrickauld.watches.companion")
        if "validation is successful" not in result.lower():
            raise ValueError(f"Validation failed for {slug}:\n{result}")
        match = re.search(r"(?:validation|generated)\s+token\s*:\s*(\S+)", result, re.IGNORECASE)
        if not match:
            match = re.search(r'"validationToken"\s*:\s*"([^"]+)"', result)
        if not match:
            raise ValueError(f"Validator returned no token for {slug}:\n{result}")
        faces.append({
            "slug": slug,
            "name": face["name"],
            "apk": filename,
            "packageName": package_name,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "validationToken": match.group(1),
            "versionCode": version,
            "versionName": f"0.1.{version}",
        })
    catalog = {
        "schemaVersion": 1,
        "commitSha": os.environ["GITHUB_SHA"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "faces": faces,
    }
    (output / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n")
    print(f"Validated and packaged {len(faces)} face(s)")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
