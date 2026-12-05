"""Verify the checked-in workspace manifest and local Markdown links."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "SHA256SUMS.txt"
# This released Markdown is byte-for-byte covered by its shipping ZIP.
# Keep its original link and check the archived destination instead.
ARCHIVED_RELEASE_LINKS = {
    (
        "hardware/fabrication/rev1-20261129-single-sided/RELEASE.md",
        "hardware/popcalc.kicad_pro",
    ): "hardware/archive/rev1-bench/popcalc.kicad_pro",
}
FENCES = re.compile(r"(?ms)^ *(`{3,}|~{3,}).*?^ *\1 *$")
INLINE_LINK = re.compile(r"!?(?:\[[^\]\n]*\])\((<[^>\n]+>|[^)\n]+)\)")
LINK_DEFINITION = re.compile(r"(?m)^ *\[[^\]\n]+\]:[ \t]+(<[^>\n]+>|\S+)")


def workspace_paths():
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, check=True, stdout=subprocess.PIPE,
    )
    return sorted(set(result.stdout.decode("utf-8").split("\0")) - {"", MANIFEST})


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            hasher.update(chunk)
    return hasher.hexdigest()


def markdown_links(path):
    source = path.read_text(encoding="utf-8-sig")
    source = FENCES.sub(lambda match: "\n" * match[0].count("\n"), source)
    for pattern in (INLINE_LINK, LINK_DEFINITION):
        for match in pattern.finditer(source):
            raw = match[1].strip()
            value = raw[1:-1] if raw.startswith("<") else raw.split(' "', 1)[0]
            absolute_windows = bool(re.match(r"^[A-Za-z]:[/\\]", value))
            parsed = urlsplit(value)
            if (parsed.scheme and not absolute_windows) or parsed.netloc:
                continue
            target = unquote(value.split("#", 1)[0]).replace("\\", "/")
            if target:
                yield source.count("\n", 0, match.start()) + 1, target


def broken_links(paths):
    published = {ROOT / name for name in paths}
    included = published | {ROOT / MANIFEST}
    included.update(parent for file in published for parent in file.parents if parent.is_relative_to(ROOT))
    for name in paths:
        path = ROOT / name
        if path.suffix.lower() != ".md" or not path.is_file():
            continue
        for line, target in markdown_links(path):
            resolved = (path.parent / target).resolve()
            if resolved.is_relative_to(ROOT):
                archived = ARCHIVED_RELEASE_LINKS.get((name, resolved.relative_to(ROOT).as_posix()))
                if archived:
                    resolved = ROOT / archived
            if resolved not in included or not resolved.exists():
                yield f"{name}:{line}: {target}"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write-manifest", action="store_true", help="record SHA-256 for the workspace")
    options = cli.parse_args()
    paths = workspace_paths()
    missing = [name for name in paths if not (ROOT / name).is_file()]
    if missing:
        cli.exit(1, "\n".join(f"Missing tracked file: {name}" for name in missing) + "\n")
    manifest = "".join(f"{digest(ROOT / name)}  {name}\n" for name in paths)
    output = ROOT / MANIFEST
    if options.write_manifest:
        output.write_text(manifest, encoding="utf-8", newline="\n")
    elif output.read_text(encoding="utf-8-sig") != manifest:
        actual = set(output.read_text(encoding="utf-8-sig").splitlines())
        fresh = set(manifest.splitlines())
        for line in sorted(fresh - actual):
            print(f"Missing or changed: {line.split('  ', 1)[1]}")
        for line in sorted(actual - fresh):
            if line[66:] not in paths:
                print(f"Stale entry: {line[66:]}")
        cli.exit(1, "Workspace manifest differs. Review the changes before regenerating it.\n")
    failures = list(broken_links(paths))
    if failures:
        cli.exit(1, "\n".join(failures) + f"\n{len(failures)} broken local Markdown links\n")
    print(f"Verified {len(paths)} files and all local Markdown links.")


if __name__ == "__main__":
    main()
