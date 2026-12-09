"""Render GitHub release notes for one version from CHANGELOG.md.

The release body is what Home Assistant shows in the update dialog (via HACS), so it is
kept short, scannable and bilingual where it matters (summary: English + Dutch).

CHANGELOG.md structure per version (see CLAUDE.md):

    ## 2026.12.02
    ### Summary
    EN: one sentence.
    NL: één zin.
    ### Highlights            (optional, 1-5 bullets)
    ### Added | Changed | Fixed | Safety | Removed   (optional, bullets)
    ### Upgrade notes         (optional, bullets: actions the user must take)

Usage: python scripts/release_notes.py VERSION [--prerelease] [--previous TAG]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "NickBootOne/victron-smart-ess"

SECTION_TITLES = {
    "highlights": "✨ Highlights",
    "added": "🆕 New",
    "changed": "🔧 Improved",
    "fixed": "🐛 Fixed",
    "safety": "🛡️ Safety",
    "removed": "🗑️ Removed",
}
ORDER = ["highlights", "added", "changed", "fixed", "safety", "removed"]


def parse_changelog(text: str, version: str) -> dict[str, list[str]]:
    """Return {section_key: lines} for ``version``; raises KeyError if missing."""
    match = re.search(rf"^## {re.escape(version)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not match:
        raise KeyError(version)
    sections: dict[str, list[str]] = {"_intro": []}
    current = "_intro"
    for line in match.group(1).strip("\n").splitlines():
        heading = re.match(r"^###\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip().lower()
            sections.setdefault(current, [])
            continue
        sections[current].append(line.rstrip())
    return {k: _trim(v) for k, v in sections.items()}


def _trim(lines: list[str]) -> list[str]:
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def render(
    version: str, sections: dict[str, list[str]], prerelease: bool, previous: str | None
) -> str:
    out: list[str] = []
    summary = {
        m.group(1).upper(): m.group(2).strip()
        for line in sections.get("summary", [])
        if (m := re.match(r"^\s*(EN|NL)\s*:\s*(.+)$", line, re.I))
    }
    if prerelease:
        out += [
            "> [!WARNING]",
            "> **Pre-release** – not yet validated on a real installation. Test in simulation mode first.",
            "> *Nog niet gevalideerd op een echte installatie. Test eerst in simulatiemodus.*",
            "",
        ]
    if summary:
        if "EN" in summary:
            out.append(f"🇬🇧 {summary['EN']}")
        if "NL" in summary:
            out += ["", f"🇳🇱 {summary['NL']}"]
        out.append("")
    elif sections.get("_intro"):
        out += [*sections["_intro"], ""]

    upgrade = sections.get("upgrade notes", [])
    out += [
        "### ⬆️ Updating",
        "- 🔄 **Restart Home Assistant** after updating (required for every update of a custom integration).",
        "- ⚙️ Your settings, overrides and history are kept.",
    ]
    out += [line for line in upgrade if line.strip()]
    out.append("")

    for key in ORDER:
        lines = sections.get(key)
        if lines:
            out += [f"### {SECTION_TITLES[key]}", *lines, ""]

    links = [
        f"📖 [Documentation](https://github.com/{REPO}#readme)",
        f"🐞 [Report an issue](https://github.com/{REPO}/issues)",
    ]
    if previous:
        links.append(f"🧾 [All changes](https://github.com/{REPO}/compare/{previous}...{version})")
    else:
        links.append(f"🧾 [Changelog](https://github.com/{REPO}/blob/{version}/CHANGELOG.md)")
    out += ["---", " · ".join(links), ""]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    parser.add_argument("--prerelease", action="store_true")
    parser.add_argument("--previous", default=None)
    parser.add_argument("--changelog", default=str(ROOT / "CHANGELOG.md"))
    args = parser.parse_args(argv)
    text = Path(args.changelog).read_text(encoding="utf-8")
    try:
        sections = parse_changelog(text, args.version)
    except KeyError:
        print(f"No '## {args.version}' section in CHANGELOG.md", file=sys.stderr)
        return 1
    if not any(sections.get(k) for k in ORDER) and not sections.get("summary"):
        print(f"CHANGELOG section for {args.version} is empty", file=sys.stderr)
        return 1
    sys.stdout.write(render(args.version, sections, args.prerelease, args.previous or None))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
