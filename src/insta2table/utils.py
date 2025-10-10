from __future__ import annotations
import os, re, io, time, logging, urllib.parse as urlparse
from typing import Optional, Tuple

log = logging.getLogger("insta2table")

def classify_url(url: str) -> Tuple[str, Optional[str]]:
    """
    Classify an Instagram URL and try to extract a shortcode when applicable.
    Returns (category, shortcode_or_none).
    Categories: 'insta-reel', 'insta-image', 'insta-page', 'not-instagram'
    """
    try:
        u = urlparse.urlparse(url)
        host = (u.netloc or "").lower()
        if "instagram.com" not in host:
            return "not-instagram", None
        path = (u.path or "/").strip("/")
        parts = path.split("/")
        if not parts or parts[0] == "":
            return "insta-page", None
        if parts[0] in {"reel", "tv", "p"}:
            shortcode = parts[1] if len(parts) > 1 else None
            if parts[0] == "reel":
                return "insta-reel", shortcode
            else:
                return "insta-image", shortcode
        # Fallback: likely a profile/page
        return "insta-page", None
    except Exception:
        return "not-instagram", None

def safe_sleep(seconds: float):
    try:
        time.sleep(seconds)
    except Exception:
        pass
