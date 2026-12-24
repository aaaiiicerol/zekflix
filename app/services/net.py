"""Utilitário HTTPS com certificados certifi."""
from __future__ import annotations

import ssl
import urllib.request


def https_open(target, timeout: int = 15):
    """urlopen com certificados do certifi (evita falhas de CA raiz no Windows)."""
    try:
        import certifi

        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()
    return urllib.request.urlopen(target, timeout=timeout, context=ctx)
