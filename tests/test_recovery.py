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
