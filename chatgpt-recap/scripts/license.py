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
_LICENSE_HASH = '62c2c0e0fe1a57de544e679645dc81467bd7ef0ba3f3df1a571cb4a6dc2c9b92'

ENV_VAR = 'RECAP_LICENSE'


def _normalize(code: str) -> str:
    return code.strip().upper()


def verify(code: str) -> bool:
    """Return True if the supplied code matches the stored license hash."""
    if not code:
        return False
    digest = hashlib.sha256(_normalize(code).encode('utf-8')).hexdigest()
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
