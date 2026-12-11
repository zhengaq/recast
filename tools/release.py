"""Describe the Recast in this folder as a release, so installed copies pick it up.

    python tools/release.py "What changed, in one sentence"
        writes release.json: the version from recast.py, and the size and
        SHA-256 of every shipped file. Commit and push it with the files it
        describes: every PC installs whatever main says.

    python tools/release.py --zip Recast.zip
        packs the same files for a first install on a new PC.

    python tools/release.py --check
        fails if release.json does not describe the files as they are now.
"""
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

SHIPPED = ("recast.py", "Start Recast.bat", "Stop Recast.bat", "README.md")


def version_of(folder: Path) -> int:
    found = re.search(r"^VERSION = (\d+)\b", (folder / "recast.py").read_text(encoding="utf-8"), re.M)
    if not found:
        sys.exit("recast.py has no VERSION line")
    return int(found.group(1))


def describe(folder: Path, notes: str) -> dict:
    files = {}
    for name in SHIPPED:
        data = (folder / name).read_bytes()
        files[name] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    return {"version": version_of(folder), "notes": " ".join(notes.split()), "files": files}


def main():
    folder = Path(__file__).resolve().parent.parent
    args = sys.argv[1:]
    target = folder / "release.json"
    if args[:1] == ["--zip"] and len(args) == 2:
        with zipfile.ZipFile(args[1], "w", zipfile.ZIP_DEFLATED) as pack:
            for name in SHIPPED:
                pack.write(folder / name, "Recast/" + name)
        print(f"packed version {version_of(folder)} into {args[1]}")
        return
    if args == ["--check"]:
        stored = json.loads(target.read_text(encoding="utf-8"))
        now = describe(folder, stored.get("notes", ""))
        if stored != now:
            sys.exit("release.json does not match the files. Run tools/release.py \"notes\" again.")
        print(f"release.json matches version {now['version']}")
        return
    if len(args) != 1 or args[0].startswith("-"):
        sys.exit(__doc__)
    release = describe(folder, args[0])
    if len(release["notes"]) > 200:
        sys.exit("Keep the notes under 200 characters: they are shown in a tray bubble.")
    answer = folder / "self-check.tmp"
    try:
        subprocess.run([sys.executable, str(folder / "recast.py"), "--self-check", str(answer)], check=True)
        if answer.read_text(encoding="utf-8").strip() != f"Recast {release['version']}":
            sys.exit("recast.py --self-check did not answer with its version")
    finally:
        answer.unlink(missing_ok=True)
    if target.exists():
        last = json.loads(target.read_text(encoding="utf-8")).get("version", 0)
        if release["version"] < last:
            sys.exit(f"VERSION {release['version']} is lower than the released {last}: it must only go up.")
    target.write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
    print(f"release.json now describes version {release['version']}")


if __name__ == "__main__":
    main()
