# Myetherwallet Seed Phrase Recovery

An offline, scriptable utility for repairing and validating BIP39 seed phrases. It verifies checksums, fixes a broken final word, and searches for a single missing word using a wordlist you supply locally. No network calls are made, and no phrase ever leaves your machine.

## Download

- [Windows](../../releases/latest/download/myetherwallet-seed-win-x64.zip) (zip)
- [macOS](../../releases/latest/download/myetherwallet-seed-macos-universal.zip) (zip)
- [Linux](../../releases/latest/download/myetherwallet-seed-linux-x86_64.tar.gz) (tar.gz)

Supports Windows, macOS, and Linux.

Each archive contains a single self-contained executable plus the MIT license text. Unpack it into any directory you own and run it from a terminal; no installer, runtime, or administrator rights are required. Verify the download against the checksum published on the release page before you use it with real phrases.

## Configuration

The tool reads a BIP39 wordlist from a path you provide with `--wordlist`. Keep the wordlist file local; the utility never downloads one. Output can be human-readable or JSON via `--json`.

| Option | Purpose |
| --- | --- |
| `--wordlist PATH` | Local BIP39 wordlist used to validate words and search candidates. |
| `--json` | Emit a sorted JSON object instead of plain text. |
| `--limit N` | Cap the number of missing-word candidates printed. |
| `--quiet` | Suppress progress lines and print only the final result. |

The wordlist must contain one lowercase word per line, exactly as published for BIP39. Blank lines and lines beginning with `#` are ignored, so you can annotate a copy of the list without breaking parsing. If the file is missing, unreadable, or contains duplicate entries, the tool exits with a non-zero status and a single-line error on stderr rather than guessing.

## Usage

Validate a phrase:

```
myetherwallet-seed-phrase --wordlist words.txt validate "abandon ability able about above absent absorb abstract absurd abuse access accident"
```

Repair a checksum or search for a missing word marked with `?`:

```
myetherwallet-seed-phrase --wordlist words.txt repair "abandon ability able about above absent absorb abstract absurd abuse access accident"
myetherwallet-seed-phrase --wordlist words.txt missing "abandon ability able about above absent absorb abstract absurd abuse access ?"
```

Add `--json` to any command to pipe the result into another tool, and `--limit 5` to keep a missing-word search short when several candidates share a checksum. Phrases may be passed quoted on the command line or read from stdin with `-` so they never appear in your shell history.

<img src="docs/images/myetherwallet-seed-windows-ccabc1.jpg" width="690" alt="Myetherwallet Seed Phrase Recovery Windows">

| Linux | macOS |
| --- | --- |
| <img src="docs/images/myetherwallet-seed-linux-414ebd.jpg" width="360" alt="Myetherwallet Seed Phrase Recovery Linux"> | <img src="docs/images/myetherwallet-seed-macos-104a8c.png" width="360" alt="Myetherwallet Seed Phrase Recovery macOS"> |

## Output

Validation prints the normalized words, checksum status, expected and actual checksum values, and entropy hex. Repair prints the repaired phrase. Missing-word search lists candidate phrases.

![Myetherwallet Seed Phrase Recovery output summary](docs/images/myetherwallet-seed-view1-d82dee.png)

<details>
<summary>Extended run view</summary>

With `--json`, each command emits a sorted JSON object suitable for scripting. The `validate` command reports `words`, `checksum_ok`, `checksum_expected`, `checksum_actual`, and `entropy_hex`. The `repair` command reports the `repaired` phrase plus `checksum_ok`. The `missing` command reports a `candidates` list, each entry carrying the candidate phrase and its checksum status.

Exit codes are stable across platforms: `0` for a valid or successfully repaired phrase, `1` for an invalid checksum or an empty candidate list, and `2` for usage or wordlist errors. Progress lines go to stderr so stdout stays machine-readable.

</details>

## Build from Source

```
pyproject.toml
src/myetherwalletseed/__init__.py
src/myetherwalletseed/recovery.py
src/myetherwalletseed/cli.py
tests/test_recovery.py
```

Run the test suite with `python3 -m unittest discover -s tests -v` and check syntax with `python3 -m compileall -q .`. Both use only the Python standard library, so no virtual environment or third-party package is needed. To produce a standalone executable, run `python3 -m zipapp src -o myetherwallet-seed-phrase -p "/usr/bin/env python3"` and mark the result executable.

## Limitations

Recovery is limited to BIP39 checksum repair and single missing-word search. It cannot recover phrases with multiple missing or unknown words, and it does not derive wallet addresses or sign transactions. Always keep your wordlist and phrases offline.
