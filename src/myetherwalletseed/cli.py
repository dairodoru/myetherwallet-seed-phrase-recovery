"""Command line interface for offline BIP39 seed phrase recovery."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .recovery import (
    RecoveryError,
    find_missing_words,
    load_wordlist,
    repair_checksum,
    validate_mnemonic,
)


def _split_phrase(phrase: str) -> list[str]:
    return [part for part in phrase.replace(",", " ").split() if part]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="myetherwallet-seed-phrase",
        description="Offline BIP39 checksum repair, missing-word search and wordlist validation.",
    )
    parser.add_argument("--wordlist", required=True, help="path to a BIP39 wordlist file")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser("validate", help="validate a mnemonic and its checksum")
    validate.add_argument("phrase", help="space separated mnemonic words")

    repair = sub.add_parser("repair", help="repair a broken checksum")
    repair.add_argument("phrase", help="space separated mnemonic words")

    missing = sub.add_parser("missing", help="search for one missing word marked with ?")
    missing.add_argument("phrase", help="space separated mnemonic words with one ? marker")
    missing.add_argument("--limit", type=int, default=16, help="maximum candidates to report")
    return parser


def _emit(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=True))
        return
    for key, value in payload.items():
        if isinstance(value, list):
            print(f"{key}:")
            for item in value:
                print(f"  - {item}")
        else:
            print(f"{key}: {value}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        wordlist = load_wordlist(args.wordlist)
        words = _split_phrase(args.phrase)
        if args.command == "validate":
            report = validate_mnemonic(words, wordlist)
            _emit(report.as_dict(), args.json)
            return 0 if report.valid else 1
        if args.command == "repair":
            report = repair_checksum(words, wordlist)
            payload = report.as_dict()
            payload["repaired"] = " ".join(report.words)
            _emit(payload, args.json)
            return 0
        candidates = find_missing_words(words, wordlist, limit=args.limit)
        _emit({"candidates": [" ".join(c) for c in candidates]}, args.json)
        return 0 if candidates else 1
    except RecoveryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
