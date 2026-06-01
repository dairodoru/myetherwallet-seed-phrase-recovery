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


