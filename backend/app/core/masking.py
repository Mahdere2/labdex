"""Secrets never leave the host: values of secret-looking variables are masked before storage."""

from __future__ import annotations

import re

SECRET_PATTERN = re.compile(r"(PASS|SECRET|TOKEN|KEY|CREDENTIAL|PRIVATE|AUTH|SALT)", re.IGNORECASE)
MASK = "********"


def mask_env(env: dict[str, str]) -> dict[str, str]:
    return {k: (MASK if SECRET_PATTERN.search(k) and v else v) for k, v in sorted(env.items())}


_URL_USERINFO = re.compile(r"([a-z][a-z0-9+.-]*://)[^/@\s]+@", re.IGNORECASE)


def mask_url_credentials(text: str) -> str:
    """Hide user:password in every URL inside free text, such as an exception message."""
    return _URL_USERINFO.sub(rf"\1{MASK}@", text)
