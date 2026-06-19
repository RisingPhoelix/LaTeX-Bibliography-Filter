# latex-bib-manager

A command-line tool that filters one or more `.bib` files down to only the references actually cited in your LaTeX documents.

## Features

- Scans any number of `.tex` files for citation keys (`\cite`, `\citep`, `\citet`, and all other `\cite*` variants)
- Searches any number of `.bib` files and extracts only the matching entries
- Auto-detects `.tex` and `.bib` files in the current directory (`-a`)
- Handles duplicate keys across `.bib` files with configurable resolution strategies
- Reports cited keys that could not be found in any `.bib` file

## Requirements

Python 3.10 or newer. No third-party dependencies.

## Usage

```
python filter_bib.py -t <file.tex> [file2.tex ...] -b <file.bib> [file2.bib ...] -o <output.bib>
python filter_bib.py -a -o <output.bib>
```

### Arguments

| Flag | Description |
|---|---|
| `-t`, `--tex` | One or more LaTeX source files to scan for citations |
| `-b`, `--bib` | One or more `.bib` files to search for entries |
| `-o`, `--output` | Output `.bib` file (**required**) |
| `-a`, `--auto` | Auto-detect all `.tex` and `.bib` files in the current directory |
| `-r`, `--resolve` | Strategy for resolving duplicate keys (see below, default: `manual`) |

`-a` and `-t`/`-b` are mutually exclusive.

### Examples

```bash
# Explicit files
python filter_bib.py -t paper.tex intro.tex -b refs.bib extra.bib -o filtered.bib

# Auto-detect everything in the current directory
python filter_bib.py -a -o filtered.bib

# Auto-detect, resolve duplicates automatically
python filter_bib.py -a -r most-fields -o filtered.bib
```

## Duplicate resolution strategies

When the same citation key appears in more than one `.bib` file, the `-r` flag controls how the conflict is resolved. Resolution only happens for keys that are actually cited in your `.tex` files.

| Strategy | Behaviour |
|---|---|
| `manual` | *(default)* Print both entries and prompt you to choose |
| `first` | Keep the entry from the first `.bib` file listed / found |
| `last` | Keep the entry from the last `.bib` file listed / found |
| `longest` | Keep the entry with the most characters (likely most complete) |
| `most-fields` | Keep the entry with the most bib fields (e.g. has `doi`, `url`, `abstract` where others don't) |
| `newest` | Keep the entry with the highest `year` value |

## Output

The output `.bib` file contains only the matched entries, sorted alphabetically by citation key. A summary is printed to stdout:

```
Scanning 2 LaTeX file(s) for citations...
  Found 42 unique citation key(s).
Parsing 3 .bib file(s)... (duplicate strategy: most-fields)
  Found 41 unique bib entry/entries.

Wrote 41 entry/entries to 'filtered.bib'.

Warning: 1 cited key(s) not found in any .bib file:
  - missingRef2024
```

## License

MIT
