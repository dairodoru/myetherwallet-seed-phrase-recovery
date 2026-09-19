"""Unit tests for offline BIP39 recovery helpers."""

from __future__ import annotations

import unittest

from myetherwalletseed.recovery import (
    RecoveryError,
    Wordlist,
    find_missing_words,
    repair_checksum,
    validate_mnemonic,
)

SAMPLE_WORDS = (
    "abandon", "ability", "able", "about", "above", "absent",
    "absorb", "abstract", "absurd", "abuse", "access", "accident",
    "account", "accuse", "achieve", "acid", "acoustic", "acquire",
    "across", "act", "action", "actor", "actress", "actual",
    "adapt", "add", "addict", "address", "adjust", "admit",
    "adult", "advance",
)


def sample_wordlist() -> Wordlist:
    return Wordlist(SAMPLE_WORDS)


def valid_twelve_word_phrase() -> list[str]:
    """Build a checksum-valid 12-word phrase from the sample wordlist."""
    base = ["abandon"] * 11 + ["abandon"]
    report = repair_checksum(base, sample_wordlist())
    return list(report.words)


class ValidateTests(unittest.TestCase):
    def test_valid_phrase_passes_checksum(self) -> None:
        wordlist = sample_wordlist()
        phrase = valid_twelve_word_phrase()
        report = validate_mnemonic(phrase, wordlist)
        self.assertTrue(report.valid)
        self.assertEqual(report.expected_checksum, report.actual_checksum)
        self.assertEqual(len(report.entropy), 16)

    def test_unknown_word_is_rejected(self) -> None:
        wordlist = sample_wordlist()
        phrase = valid_twelve_word_phrase()
        phrase[0] = "zzzz"
        with self.assertRaises(RecoveryError):
            validate_mnemonic(phrase, wordlist)

    def test_wrong_word_count_is_rejected(self) -> None:
        wordlist = sample_wordlist()
        with self.assertRaises(RecoveryError):
            validate_mnemonic(["abandon"] * 13, wordlist)


class RepairTests(unittest.TestCase):
    def test_repair_fixes_broken_checksum(self) -> None:
        wordlist = sample_wordlist()
        broken = ["abandon"] * 11 + ["ability"]
        before = validate_mnemonic(broken, wordlist)
        self.assertFalse(before.valid)
        repaired = repair_checksum(broken, wordlist)
        self.assertTrue(repaired.valid)
        self.assertTrue(validate_mnemonic(repaired.words, wordlist).valid)
        self.assertEqual(repaired.words[:11], tuple(broken[:11]))

    def test_repair_is_idempotent_for_valid_phrase(self) -> None:
        wordlist = sample_wordlist()
        phrase = valid_twelve_word_phrase()
        first = repair_checksum(phrase, wordlist)
        second = repair_checksum(first.words, wordlist)
        self.assertEqual(first.words, second.words)


class MissingWordTests(unittest.TestCase):
    def test_missing_word_search_finds_original(self) -> None:
        wordlist = sample_wordlist()
        phrase = valid_twelve_word_phrase()
        original_last = phrase[-1]
        masked = phrase[:-1] + ["?"]
        candidates = find_missing_words(masked, wordlist)
        self.assertIn(tuple(phrase), candidates)
        self.assertTrue(all(candidate[-1] == original_last for candidate in candidates if candidate == tuple(phrase)))

    def test_missing_word_requires_single_marker(self) -> None:
        wordlist = sample_wordlist()
        phrase = valid_twelve_word_phrase()
        with self.assertRaises(RecoveryError):
            find_missing_words(phrase, wordlist)


if __name__ == "__main__":
    unittest.main()
