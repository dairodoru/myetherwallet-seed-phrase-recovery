"""BIP39 checksum repair, missing-word search and wordlist validation.

All operations are offline and deterministic. Wordlists are supplied by the
caller as a path to a text file with one word per line, so no large lookup
table is embedded in this package.
"""

