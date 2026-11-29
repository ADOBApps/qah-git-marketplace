#!/usr/bin/env python3
"""Move large, already-published payloads from Git blobs to Release assets.

Runs inside GitHub Actions: the archives are already in the checkout, so the
586 MB of uploads use the runner's bandwidth instead of the maintainer's
uplink.  The result is proposed as a pull request (the branch is protected);
nothing is written to the default branch directly.

For each version whose catalog size is above the threshold:

1. verify the archive against the catalog ``sha256``/``size``;
2. create ``<id>-v<version>`` if it does not exist and upload the archive;
3. point the catalog entry at the asset URL and drop its ``path``;
4. remove the archive from the tree.

Versions that already carry a ``url`` but still keep a ``path`` only have the
redundant blob removed, after checking that the asset really exists.

Environment: ``GH_TOKEN`` (Actions provides it), ``GITHUB_REPOSITORY``,
``PLUGIN`` (optional id filter), ``THRESHOLD_MB`` (default 4).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.json"
BRANCH = "migrate/release-assets"
CHUNK = 1024 * 1024


def gh(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["gh", *args], check=False, capture_output=True, text=True
    )
    if check and result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        raise SystemExit(f"gh {' '.join(args)} failed ({result.returncode})")
    return result


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def asset_for(repo: str, tag: str, name: str) -> Tuple[int, int]:
    """Return (size, id) of the named asset, or (0, 0) when absent."""
    release = json.loads(
        gh("api", f"repos/{repo}/releases/tags/{tag}").stdout
    )
    for asset in release.get("assets") or []:
        if asset.get("name") == name:
            return int(asset.get("size") or 0), int(asset.get("id") or 0)
    return 0, 0


def ensure_release(repo: str, tag: str, title: str, notes: str) -> None:
    if gh("release", "view", tag, check=False).returncode == 0:
        return
    gh("release", "create", tag, "--title", title, "--notes", notes or title)


def main() -> int:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not repo:
        raise SystemExit("GITHUB_REPOSITORY is not set")
    plugin_filter = os.environ.get("PLUGIN", "").strip()
    threshold = int(float(os.environ.get("THRESHOLD_MB", "4")) * 1024 * 1024)

    catalog = json.loads(INDEX.read_text(encoding="utf-8"))
    moved: List[Dict[str, Any]] = []
    dropped: List[Dict[str, Any]] = []
    skipped: List[str] = []

    for plugin in catalog.get("plugins") or []:
        plugin_id = str(plugin.get("id") or "")
        if plugin_filter and plugin_id != plugin_filter:
            continue
        for entry in plugin.get("versions") or []:
            version = str(entry.get("version") or "")
            path = str(entry.get("path") or "")
            if not path:
                continue
            archive = ROOT / path
            if entry.get("url"):
                # Already served from a Release; only the duplicate blob goes.
                if not archive.is_file():
                    continue
                size, _asset_id = asset_for(
                    repo,
                    f"{plugin_id}-v{version}",
                    archive.name,
                )
                if size != archive.stat().st_size:
                    skipped.append(
                        f"{plugin_id} {version}: asset missing or size differs"
                    )
                    continue
                entry["path"] = ""
                dropped.append(
                    {
                        "id": plugin_id,
                        "version": version,
                        "size": archive.stat().st_size,
                        "url": entry["url"],
                        "path": path,
                    }
                )
                continue

            if not archive.is_file():
                skipped.append(f"{plugin_id} {version}: {path} not in the tree")
                continue
            size = archive.stat().st_size
            if size <= threshold:
                continue
            digest = sha256(archive)
            expected = str(entry.get("sha256") or "").lower()
            if expected and digest != expected:
                raise SystemExit(
                    f"{plugin_id} {version}: sha256 mismatch for {path}"
                )
            if int(entry.get("size") or 0) and int(entry["size"]) != size:
                raise SystemExit(
                    f"{plugin_id} {version}: size mismatch for {path}"
                )

            tag = f"{plugin_id}-v{version}"
            filename = archive.name
            url = (
                f"https://github.com/{repo}/releases/download/{tag}/"
                f"{filename}"
            )
            print(f"{plugin_id} {version}: uploading {size} bytes -> {tag}")
            ensure_release(
                repo,
                tag,
                f"{plugin.get('name') or plugin_id} {version}",
                str(entry.get("changelog") or ""),
            )
            existing_size, _ = asset_for(repo, tag, filename)
            if existing_size != size:
                gh("release", "upload", tag, str(archive), "--clobber")
            entry["url"] = url
            entry["path"] = ""
            moved.append(
                {
                    "id": plugin_id,
                    "version": version,
                    "size": size,
                    "url": url,
                    "path": path,
                }
            )

    if skipped:
        print("skipped:")
        for line in skipped:
            print(f"  - {line}")
    if not moved and not dropped:
        print("Nothing to migrate.")
        return 0

    INDEX.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    removal = [item["path"] for item in moved + dropped]
    subprocess.run(["git", "rm", "-q", "--", *removal], check=True)

    check = subprocess.run(
        [sys.executable, str(ROOT / ".github" / "validate_marketplace.py")],
        capture_output=True,
        text=True,
    )
    print(check.stdout.strip() or check.stderr.strip())
    if check.returncode != 0:
        raise SystemExit("catalog validation failed; no pull request created")

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(
        [
            "git",
            "config",
            "user.email",
            "github-actions[bot]@users.noreply.github.com",
        ],
        check=True,
    )
    subprocess.run(["git", "checkout", "-B", BRANCH], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    message = (
        f"Serve {len(moved) + len(dropped)} payload(s) from Release assets\n\n"
        + "\n".join(
            f"{item['id']} {item['version']}: {item['size']} bytes"
            for item in moved + dropped
        )
    )
    subprocess.run(["git", "commit", "-q", "-m", message], check=True)
    subprocess.run(["git", "push", "-f", "origin", BRANCH], check=True)

    body = [
        "Moves already-published archives out of the Git tree and into "
        "Release assets. Catalog entries keep `url`, `sha256` and `size`; "
        "installs verify both before unpacking.",
        "",
        "| plugin | version | size | asset |",
        "|---|---|---|---|",
    ]
    for item in moved + dropped:
        body.append(
            f"| {item['id']} | {item['version']} | {item['size']} | "
            f"[asset]({item['url']}) |"
        )
    body.append("")
    body.append(
        "History is **not** rewritten: this removes the blobs from the tip, "
        "so a fresh clone still walks older commits. A separate `filter-repo` "
        "run is needed to shrink the clone size."
    )
    existing = gh(
        "pr", "list", "--head", BRANCH, "--json", "number", "--jq", ".[0].number",
        check=False,
    )
    number = existing.stdout.strip()
    if number:
        print(f"Pull request already open: #{number}")
    else:
        created = gh(
            "pr", "create",
            "--base", os.environ.get("GITHUB_REF_NAME", "master"),
            "--head", BRANCH,
            "--title", "Serve large payloads from Release assets",
            "--body", "\n".join(body),
        )
        print(created.stdout.strip())

    for item in moved:
        print(f"moved  {item['id']} {item['version']} -> {item['url']}")
    for item in dropped:
        print(f"dropped duplicate blob for {item['id']} {item['version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
