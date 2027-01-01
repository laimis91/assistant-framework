#!/usr/bin/env python3
"""Fail when docs/instruction-block.md, its version table, the README notice and version.txt do not agree.

A changed block needs a higher version, a new table row with the framework version in version.txt, and a new notice.
The version line is the block's second line, and every table row that main has stays.

People paste the block into their own files, so a change they are not told about never reaches them.
The rule is R-IP-5 in docs/specs/instruction-placement.md.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

START = "<!-- ASSISTANT_FRAMEWORK_AGENTS_MD_START -->"
END = "<!-- ASSISTANT_FRAMEWORK_AGENTS_MD_END -->"
BLOCK_FILE = "docs/instruction-block.md"
VERSION_LINE = re.compile(r"^<!-- Block version: (\d+) \((\d{4}-\d{2}-\d{2})\) -->$", re.M)
TABLE_ROW = re.compile(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \|.*\| `([0-9a-f]{16})` \|$", re.M)
NOTICE = re.compile(r"\*\*Global instructions changed in (\d+\.\d+\.\d+) \((\d{4}-\d{2}-\d{2}), block version (\d+)\)\.\*\*")


def block_text(page):
    """Return the block with its markers, or None when the page does not hold exactly one."""
    if page.count(START) != 1 or page.count(END) != 1 or page.index(START) > page.index(END):
        return None
    return page[page.index(START):page.index(END) + len(END)]


def short_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def last_version(page):
    """The version in the table's last row. A page from before the table counts as version 1."""
    rows = TABLE_ROW.findall(page)
    return int(rows[-1][0]) if rows else 1


def problems(page, readme, base_page, release):
    block = block_text(page)
    if block is None:
        return [f"{BLOCK_FILE} must hold exactly one block between {START} and {END}"]
    rows = TABLE_ROW.findall(page)
    if not rows:
        return [f"{BLOCK_FILE} has no version table"]
    found = []
    versions = [int(row[0]) for row in rows]
    version, date, framework, table_hash = versions[-1], rows[-1][1].strip(), rows[-1][2].strip(), rows[-1][3]
    if any(later <= earlier for earlier, later in zip(versions, versions[1:])):
        found.append(f"the versions in the table do not increase: {versions}")
    if table_hash != short_hash(block):
        found.append(f"the block text changed: its hash is {short_hash(block)}, but the last row of the table has "
                     f"{table_hash}; raise the version, add a row and update the README notice")
    stated = VERSION_LINE.findall(block)
    if stated != [(str(version), date)]:
        found.append(f"the block must say once that it is version {version} ({date}), as the table does; it says {stated}")
    elif not VERSION_LINE.fullmatch(block.splitlines()[1]):
        found.append("the version line must be the block's second line, because the page tells people to look there")
    notices = NOTICE.findall(readme)
    if len(notices) != 1:
        found.append(f"README.md must hold exactly one notice about the global instructions; it has {len(notices)}")
    elif notices[0] != (framework, date, str(version)):
        found.append(f"the README notice names version {notices[0][2]} ({notices[0][1]}) in framework {notices[0][0]}, "
                     f"but the table ends with version {version} ({date}) in framework {framework}")
    base_block = None if base_page is None else block_text(base_page)
    if base_block is not None and base_block != block and version <= last_version(base_page):
        found.append(f"the block differs from the one on main, but its version {version} is not higher than "
                     f"{last_version(base_page)} there")
    if base_block is not None and base_block != block and framework != release:
        found.append(f"the table says that framework {framework} ships the changed block, but version.txt says {release}")
    kept = {(row[0], row[3]) for row in rows}
    for old in TABLE_ROW.findall(base_page or ""):
        if (old[0], old[3]) not in kept:
            found.append(f"the table on main has a row for version {old[0]} that is gone or has another hash here; "
                         "keep it and add a row, so that people with that version still find it")
    return found


def page_on_main(repo):
    """The block page at the commit where this branch left main; None, with a warning, when it is not here."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
        return done.stdout if done.returncode == 0 else None

    base = git("merge-base", "HEAD", "origin/main")
    page = git("show", f"{base.strip()}:{BLOCK_FILE}") if base else None
    if page is None:
        text = ("cannot compare the block with main: no common commit with origin/main that holds it. "
                "Fetch main with its history first (git fetch origin main; in a shallow clone also --unshallow).")
        if os.environ.get("CI"):
            sys.exit(text)
        print(f"warning: {text}", file=sys.stderr)
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--base-file", type=Path, help="compare with this page instead of the one on origin/main")
    args = parser.parse_args()
    page = (args.repo / BLOCK_FILE).read_text(encoding="utf-8")
    readme = (args.repo / "README.md").read_text(encoding="utf-8")
    base_page = args.base_file.read_text(encoding="utf-8") if args.base_file else page_on_main(args.repo)
    release = (args.repo / "version.txt").read_text(encoding="utf-8").strip()
    found = problems(page, readme, base_page, release)
    if found:
        sys.exit("\n".join(found))
    print(f"instruction block version {last_version(page)} ({short_hash(block_text(page))}) matches its table and the README notice")


if __name__ == "__main__":
    main()
