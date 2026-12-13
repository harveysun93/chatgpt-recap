"""Offline license gate.

The plaintext license code is never stored in this package; only its SHA-256
hash is kept here. To issue a new code, generate one and replace
``_LICENSE_HASH`` with its normalized (trimmed, uppercase) SHA-256 digest.
"""
import hashlib
import hmac
import os
import sys

# SHA-256 hex digest of the issued, normalized license code.
_LICENSE_HASH = '81b87a2200d0e80e7c7744ba67d3e5cf30317f4fe061093177257c7ad807c529'

ENV_VAR = 'RECAP_LICENSE'


def _normalize(code: str) -> str:
    return code.strip().upper()


def verify(code: str) -> bool:
    """Return True if the supplied code is six digits matching the stored hash."""
    if not code:
        return False
    normalized = _normalize(code)
    if len(normalized) != 6 or not normalized.isdigit():
        return False
    digest = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    return hmac.compare_digest(digest, _LICENSE_HASH)


def obtain_code(arg_code: str | None) -> str:
    """Resolve the code from the CLI flag, environment variable, or prompt.

    Falls back to an interactive prompt only when attached to a terminal.
    """
    code = arg_code or os.environ.get(ENV_VAR, '')
    if not code and sys.stdin.isatty():
        try:
            code = input('License code: ').strip()
        except EOFError:
            code = ''
    return code
