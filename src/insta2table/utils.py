from __future__ import annotations
import os, re, io, time, logging, urllib.parse as urlparse
from typing import Optional, Tuple

log = logging.getLogger("insta2table")

def classify_url(url: str) -> Tuple[str, Optional[str]]:
    """
    Returns (category, shortcode_or_none)

    Categories:
      - insta-reel  -> path contains '/reel/<shortcode>'
      - insta-image -> path contains '/p/<shortcode>' or '/tv/<shortcode>'
      - insta-page  -> instagram host but not a specific post
      - not-instagram -> non-instagram host
    """
    try:
        u = urlparse.urlparse(url)
        host = (u.netloc or "").lower()
        if "instagram.com" not in host:
            return "not-instagram", None

        # split and remove empty segments
        parts = [p for p in (u.path or "/").split("/") if p]

        # search known markers anywhere in the path
        for marker in ("reel", "p", "tv"):
            if marker in parts:
                idx = parts.index(marker)
                shortcode = parts[idx + 1] if len(parts) > idx + 1 else None
                if marker == "reel":
                    return "insta-reel", shortcode
                else:
                    return "insta-image", shortcode

        return "insta-page", None
    except Exception:
        return "not-instagram", None

def safe_sleep(seconds: float):
    try:
        time.sleep(seconds)
    except Exception:
        pass
