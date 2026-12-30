"""Shape checks for identity values (emails, display names) shared by the seed and the API."""

import re

MAX_EMAIL_LEN = 254  # the practical limit for an email address (RFC 5321)
MAX_NAME_LEN = 100

# Deliberately simple and the same shape the pipeline accepts: no spaces, one '@', a dot after it.
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+[.][^@\s]+")


def is_valid_email(value: str) -> bool:
    return len(value) <= MAX_EMAIL_LEN and _EMAIL.fullmatch(value) is not None
