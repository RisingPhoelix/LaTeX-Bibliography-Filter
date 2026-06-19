#!/usr/bin/env python3
"""
filter_bib.py — Extract only cited references from .bib files.

Usage:
    python filter_bib.py -t paper.tex [more.tex ...] -b refs.bib [more.bib ...] -o output.bib
    python filter_bib.py -a -o output.bib
    python filter_bib.py -a -r most-fields -o output.bib
"""

import argparse
import re
import sys
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# Resolve strategies
# ---------------------------------------------------------------------------

RESOLVE_CHOICES = ["manual", "first", "last", "longest", "most-fields", "newest"]


def _count_fields(entry: str) -> int:
    """Count the number of bib fields (lines containing ' = ')."""
    return sum(1 for line in entry.splitlines() if re.search(r"\w+\s*=", line))


def _extract_year(entry: str) -> int:
    """Return the year value from a bib entry, or 0 if absent/unparseable."""
    m = re.search(r"\byear\s*=\s*[{\"]?(\d{4})[}\"]?", entry, re.IGNORECASE)
    return int(m.group(1)) if m else 0


def _autoresolve(
    key: str,
    occurrences: list[tuple[Path, str]],
    strategy: str,
) -> str:
    """Pick one entry automatically according to *strategy*; log the decision."""
    if strategy == "first":
        chosen_idx = 0
    elif strategy == "last":
        chosen_idx = len(occurrences) - 1
    elif strategy == "longest":
        chosen_idx = max(range(len(occurrences)), key=lambda i: len(occurrences[i][1]))
    elif strategy == "most-fields":
        chosen_idx = max(range(len(occurrences)), key=lambda i: _count_fields(occurrences[i][1]))
    elif strategy == "newest":
        chosen_idx = max(range(len(occurrences)), key=lambda i: _extract_year(occurrences[i][1]))
    else:
        raise ValueError(f"Unknown strategy: {strategy!r}")

    chosen_source = occurrences[chosen_idx][0]
    print(
        f"  Duplicate '{key}': auto-resolved via '{strategy}' "
        f"→ keeping entry from '{chosen_source}'."
    )
    return occurrences[chosen_idx][1]


# ---------------------------------------------------------------------------
# Core parsing
# ---------------------------------------------------------------------------

def find_citation_keys(tex_files: list[Path]) -> set[str]:
    """Extract all citation keys from LaTeX files."""
    cite_pattern = re.compile(r"\\cite[a-zA-Z*]*(?:\[[^\]]*\])*\{([^}]+)\}")
    keys: set[str] = set()
    for tex_file in tex_files:
        text = tex_file.read_text(encoding="utf-8", errors="replace")
        for match in cite_pattern.finditer(text):
            for key in match.group(1).split(","):
                keys.add(key.strip())
    return keys


def parse_bib_entries(
    bib_files: list[Path],
    cited_keys: set[str],
    resolve: str = "manual",
) -> dict[str, str]:
    """
    Parse .bib files and return a dict mapping citation key -> chosen entry text.
    Duplicate resolution is only performed for keys present in *cited_keys*.
    """
    seen: dict[str, list[tuple[Path, str]]] = {}
    entry_start = re.compile(r"@(\w+)\s*\{", re.IGNORECASE)

    for bib_file in bib_files:
        text = bib_file.read_text(encoding="utf-8", errors="replace")
        pos = 0
        while pos < len(text):
            m = entry_start.search(text, pos)
            if not m:
                break
            if m.group(1).lower() == "comment":
                pos = m.end()
                continue

            depth = 1
            i = m.end()
            while i < len(text) and depth > 0:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1

            entry_text = text[m.start():i]
            key_match = re.match(r"@\w+\s*\{\s*([^,\s]+)", entry_text, re.IGNORECASE)
            if key_match:
                key = key_match.group(1).strip()
                if key and key in cited_keys:
                    seen.setdefault(key, []).append((bib_file, entry_text))

            pos = i

    entries: dict[str, str] = {}
    for key, occurrences in seen.items():
        if len(occurrences) == 1:
            entries[key] = occurrences[0][1]
        elif resolve == "manual":
            entries[key] = _resolve_manual(key, occurrences)
        else:
            entries[key] = _autoresolve(key, occurrences, resolve)

    return entries


def _resolve_manual(key: str, occurrences: list[tuple[Path, str]]) -> str:
    """Print all duplicate entries and ask the user which to keep."""
    sep = "=" * 60
    print(f"\n{sep}")
    print(f"DUPLICATE KEY: '{key}' appears {len(occurrences)} time(s):\n")
    for idx, (source, text) in enumerate(occurrences, 1):
        print(f"  [{idx}] from '{source}':")
        print(textwrap.indent(text, "      "))
        print()

    while True:
        raw = input(f"  Keep which entry? Enter 1–{len(occurrences)}: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(occurrences):
            return occurrences[int(raw) - 1][1]
        print(f"  Please enter a number between 1 and {len(occurrences)}.")


# ---------------------------------------------------------------------------
# File auto-detection
# ---------------------------------------------------------------------------

def auto_detect(output_path: Path) -> tuple[list[Path], list[Path]]:
    """Find all .tex and .bib files in cwd, excluding the output file."""
    cwd = Path.cwd()
    tex_files = sorted(cwd.glob("*.tex"))
    bib_files = sorted(
        f for f in cwd.glob("*.bib") if f.resolve() != output_path.resolve()
    )
    return tex_files, bib_files


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Filter .bib file(s) to only entries cited in LaTeX files."
    )
    parser.add_argument(
        "-a", "--auto", action="store_true",
        help="Auto-detect all .tex and .bib files in the current directory",
    )
    parser.add_argument(
        "-t", "--tex", nargs="+", metavar="TEX",
        help="LaTeX source files to scan for citations",
    )
    parser.add_argument(
        "-b", "--bib", nargs="+", metavar="BIB",
        help=".bib files to search for entries",
    )
    parser.add_argument(
        "-o", "--output", required=True, metavar="OUTPUT",
        help="Output .bib file path",
    )
    parser.add_argument(
        "-r", "--resolve",
        choices=RESOLVE_CHOICES,
        default="manual",
        metavar="STRATEGY",
        help=(
            "How to resolve duplicate bib keys. "
            f"Choices: {', '.join(RESOLVE_CHOICES)} (default: manual). "
            "manual=ask interactively; first/last=source file order; "
            "longest=most characters; most-fields=most bib fields; "
            "newest=highest year value."
        ),
    )
    args = parser.parse_args()

    output_path = Path(args.output)

    if args.auto:
        if args.tex or args.bib:
            print("Error: -a/--auto cannot be combined with -t or -b.", file=sys.stderr)
            sys.exit(1)
        tex_files, bib_files = auto_detect(output_path)
        if not tex_files:
            print("Error: no .tex files found in the current directory.", file=sys.stderr)
            sys.exit(1)
        if not bib_files:
            print("Error: no .bib files found in the current directory.", file=sys.stderr)
            sys.exit(1)
        print("Auto-detected files:")
        print("  .tex: " + ", ".join(f.name for f in tex_files))
        print("  .bib: " + ", ".join(f.name for f in bib_files))
    else:
        if not args.tex or not args.bib:
            print(
                "Error: provide -t and -b, or use -a to auto-detect files.",
                file=sys.stderr,
            )
            sys.exit(1)
        tex_files = [Path(p) for p in args.tex]
        bib_files = [Path(p) for p in args.bib]
        for f in tex_files + bib_files:
            if not f.exists():
                print(f"Error: file not found: {f}", file=sys.stderr)
                sys.exit(1)

    print(f"Scanning {len(tex_files)} LaTeX file(s) for citations...")
    cited_keys = find_citation_keys(tex_files)
    print(f"  Found {len(cited_keys)} unique citation key(s).")

    print(f"Parsing {len(bib_files)} .bib file(s)... (duplicate strategy: {args.resolve})")
    all_entries = parse_bib_entries(bib_files, cited_keys=cited_keys, resolve=args.resolve)
    print(f"  Found {len(all_entries)} unique bib entry/entries.")

    matched: dict[str, str] = {}
    missing: list[str] = []
    for key in sorted(cited_keys):
        if key in all_entries:
            matched[key] = all_entries[key]
        else:
            missing.append(key)

    output_path.write_text(
        "\n\n".join(matched[k] for k in sorted(matched)) + "\n",
        encoding="utf-8",
    )

    print(f"\nWrote {len(matched)} entry/entries to '{output_path}'.")

    if missing:
        print(f"\nWarning: {len(missing)} cited key(s) not found in any .bib file:")
        for key in missing:
            print(f"  - {key}")


if __name__ == "__main__":
    main()
