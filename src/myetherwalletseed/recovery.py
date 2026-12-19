"""BIP39 checksum repair, missing-word search and wordlist validation.

All operations are offline and deterministic. Wordlists are supplied by the
caller as a path to a text file with one word per line, so no large lookup
table is embedded in this package.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

BIP39_WORD_COUNTS = (12, 15, 18, 21, 24)
_INDEX_BITS = 11


class RecoveryError(ValueError):
    """Raised when a mnemonic or wordlist cannot be processed."""


@dataclass(frozen=True)
class Wordlist:
    """An ordered BIP39 wordlist with index lookup."""

    words: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.words:
            raise RecoveryError("wordlist is empty")
        if len(set(self.words)) != len(self.words):
            raise RecoveryError("wordlist contains duplicate entries")
        for word in self.words:
            if not word or word.strip() != word or word.lower() != word:
                raise RecoveryError(f"invalid wordlist entry: {word!r}")

    def __len__(self) -> int:
        return len(self.words)

    def index_of(self, word: str) -> int:
        try:
            return self.words.index(word)
        except ValueError as exc:
            raise RecoveryError(f"word not in wordlist: {word!r}") from exc

    def contains(self, word: str) -> bool:
        return word in self.words


@dataclass(frozen=True)
class ChecksumReport:
    """Result of validating or repairing a mnemonic."""

    words: tuple[str, ...]
    valid: bool
    expected_checksum: int
    actual_checksum: int
    entropy: bytes

    def as_dict(self) -> dict[str, object]:
        return {
            "words": list(self.words),
            "valid": self.valid,
            "expected_checksum": self.expected_checksum,
            "actual_checksum": self.actual_checksum,
            "entropy_hex": self.entropy.hex(),
        }


def load_wordlist(path: str | Path) -> Wordlist:
    """Load a wordlist from a text file, one word per line."""
    source = Path(path)
    if not source.is_file():
        raise RecoveryError(f"wordlist file not found: {source}")
    raw = source.read_text(encoding="utf-8").splitlines()
    words = tuple(line.strip() for line in raw if line.strip())
    if not words:
        raise RecoveryError(f"wordlist file is empty: {source}")
    return Wordlist(words)


def normalize_words(words: Iterable[str]) -> tuple[str, ...]:
    """Normalize a mnemonic into lowercase, whitespace-trimmed words."""
    normalized = tuple(word.strip().lower() for word in words if word.strip())
    if not normalized:
        raise RecoveryError("mnemonic is empty")
    return normalized


def _checksum_bits(word_count: int) -> int:
    if word_count not in BIP39_WORD_COUNTS:
        allowed = ", ".join(str(n) for n in BIP39_WORD_COUNTS)
        raise RecoveryError(f"unsupported word count {word_count}; expected one of {allowed}")
    return word_count // 3


def _encode_indices(words: Sequence[str], wordlist: Wordlist) -> int:
    value = 0
    for word in words:
        value = (value << _INDEX_BITS) | wordlist.index_of(word)
    return value


def _split_entropy(value: int, word_count: int) -> tuple[bytes, int]:
    checksum_bits = _checksum_bits(word_count)
    total_bits = word_count * _INDEX_BITS
    entropy_bits = total_bits - checksum_bits
    entropy_value = value >> checksum_bits
    actual_checksum = value & ((1 << checksum_bits) - 1)
    entropy = entropy_value.to_bytes(entropy_bits // 8, "big")
    return entropy, actual_checksum


def _expected_checksum(entropy: bytes, checksum_bits: int) -> int:
    digest = hashlib.sha256(entropy).digest()
    top_bits = int.from_bytes(digest, "big") >> (256 - checksum_bits)
    return top_bits


def _indices_to_words(value: int, word_count: int, wordlist: Wordlist) -> tuple[str, ...]:
    mask = (1 << _INDEX_BITS) - 1
    out: list[str] = []
    for shift in range((word_count - 1) * _INDEX_BITS, -1, -_INDEX_BITS):
        index = (value >> shift) & mask
        if index >= len(wordlist):
            raise RecoveryError(f"word index {index} out of range for wordlist")
        out.append(wordlist.words[index])
    return tuple(out)


def validate_mnemonic(words: Sequence[str], wordlist: Wordlist) -> ChecksumReport:
    """Check word membership and the BIP39 checksum of a mnemonic."""
    normalized = normalize_words(words)
    word_count = len(normalized)
    checksum_bits = _checksum_bits(word_count)
    for word in normalized:
        if not wordlist.contains(word):
            raise RecoveryError(f"word not in wordlist: {word!r}")
    value = _encode_indices(normalized, wordlist)
    entropy, actual = _split_entropy(value, word_count)
    expected = _expected_checksum(entropy, checksum_bits)
    return ChecksumReport(
        words=normalized,
        valid=actual == expected,
        expected_checksum=expected,
        actual_checksum=actual,
        entropy=entropy,
    )


def repair_checksum(words: Sequence[str], wordlist: Wordlist) -> ChecksumReport:
    """Rewrite the final word so the checksum matches the leading entropy."""
    normalized = normalize_words(words)
    word_count = len(normalized)
    checksum_bits = _checksum_bits(word_count)
    for word in normalized:
        if not wordlist.contains(word):
            raise RecoveryError(f"word not in wordlist: {word!r}")
    value = _encode_indices(normalized, wordlist)
    entropy, actual = _split_entropy(value, word_count)
    expected = _expected_checksum(entropy, checksum_bits)
    if actual == expected:
        return ChecksumReport(normalized, True, expected, actual, entropy)
    repaired_value = (int.from_bytes(entropy, "big") << checksum_bits) | expected
    repaired = _indices_to_words(repaired_value, word_count, wordlist)
    return ChecksumReport(repaired, True, expected, expected, entropy)


def find_missing_words(
    words: Sequence[str],
    wordlist: Wordlist,
    *,
    limit: int = 16,
) -> list[tuple[str, ...]]:
    """Search for a single missing word (marked with ``?``) that restores checksum."""
    normalized = normalize_words(words)
    word_count = len(normalized)
    _checksum_bits(word_count)
    missing = [i for i, word in enumerate(normalized) if word in {"?", "_"}]
    if len(missing) != 1:
        raise RecoveryError("exactly one missing word marker ('?') is required")
    slot = missing[0]
    candidates: list[tuple[str, ...]] = []
    for candidate in wordlist.words:
        trial = list(normalized)
        trial[slot] = candidate
        report = validate_mnemonic(trial, wordlist)
        if report.valid:
            candidates.append(tuple(trial))
            if len(candidates) >= limit:
                break
    return candidates
