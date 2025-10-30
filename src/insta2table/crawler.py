from __future__ import annotations
import os, csv, io, logging, requests
from typing import List
from dataclasses import dataclass
from .utils import classify_url, safe_sleep

from itertools import cycle
from typing import Iterable, Optional, Iterator
import random
import itertools

def _read_list_from_file(path: Optional[str]) -> list:
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        return []
    return [line.strip() for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]

def _coerce_list(env_var: Optional[str]) -> list:
    if not env_var:
        return []
    # Accept comma-separated lists or newline separated
    items = [i.strip() for i in env_var.replace("\\r","").split(",") if i.strip()]
    if len(items) == 1 and "\\n" in env_var:
        items = [i.strip() for i in env_var.splitlines() if i.strip()]
    return items

def _make_cycle(items: Iterable[str]) -> Iterator[str]:
    items = list(items) or [None]
    # If only one item and None, cycle will yield None allowing caller to skip proxies/UA when None.
    return cycle(items)

def _apply_to_instaloader_session(L, user_agent: Optional[str], proxy: Optional[str]):
    """
    Apply user-agent & proxy settings to an Instaloader session if available.
    We try to update L.context._session (requests.Session) headers & proxies.
    """
    try:
        if getattr(L, 'context', None) and hasattr(L.context, '_session'):
            sess = getattr(L.context, '_session')
            if user_agent:
                sess.headers.update({'User-Agent': user_agent})
            if proxy:
                sess.proxies.update({'http': proxy, 'https': proxy})
    except Exception:
        pass


log = logging.getLogger("insta2table")

try:
    import instaloader
except Exception as e:
    instaloader = None
    log.warning("Instaloader not available: %s", e)

# Optional OCR deps
try:
    from PIL import Image
    import pytesseract
except Exception:
    Image = None
    pytesseract = None

@dataclass
class Row:
    url: str
    category: str
    caption: str = ""
    image_urls: str = ""
    image_text: str = ""
    image_count: int = 0
    error: str = ""

def _login_loader():
    if instaloader is None:
        return None
    L = instaloader.Instaloader(download_pictures=False, download_comments=False, save_metadata=False, compress_json=False)
    user = os.getenv("IG_USER")
    pw = os.getenv("IG_PASS")
    if user and pw:
        try:
            L.login(user, pw)
            log.info("Logged into Instagram as %s", user)
        except Exception as e:
            log.warning("Login failed; continuing unauthenticated: %s", e)
    return L

def _fetch_post(L, shortcode: str):
    try:
        return instaloader.Post.from_shortcode(L.context, shortcode)
    except Exception as e:
        log.debug("Failed fetching shortcode %s: %s", shortcode, e)
        return None

def _gather_image_urls(post) -> List[str]:
    urls = []
    try:
        if post.typename == "GraphSidecar":
            for node in post.get_sidecar_nodes():
                if not node.is_video and node.display_url:
                    urls.append(node.display_url)
        else:
            if not post.is_video and getattr(post, "url", None):
                urls.append(post.url)
    except Exception as e:
        log.debug("Error collecting image URLs: %s", e)
    return urls

def _ocr_images(urls: List[str]) -> str:
    # uses outer ua_cycle/proxy_cycle if available (rotates per image)
    if not urls or Image is None or pytesseract is None:
        return ""
    texts = []
    for u in urls:
        try:
            hdrs = {}
            try:
                ua = next(ua_cycle)
            except Exception:
                ua = None
            try:
                proxy = next(proxy_cycle)
            except Exception:
                proxy = None
            if ua:
                hdrs['User-Agent'] = ua
            kwargs = {'timeout': 30}
            if hdrs:
                kwargs['headers'] = hdrs
            if proxy:
                kwargs['proxies'] = {'http': proxy, 'https': proxy}
            r = requests.get(u, **kwargs)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content))
            txt = pytesseract.image_to_string(img)
            if txt:
                texts.append(txt.strip())
        except Exception:
            continue
    return " || ".join(t.strip() for t in texts if t.strip())

def crawl_links(links_path: str, out_csv: str, do_ocr: bool = True, proxies: Optional[Iterable[str]] = None, user_agents: Optional[Iterable[str]] = None) -> str:
    """
    Read links from file, fetch caption & image URLs (and optionally OCR), write CSV.
    Returns the output CSV path.
    """
    L = _login_loader() if instaloader else None

    # Prepare proxy & user-agent cycles. Sources (in priority):
    # 1) explicit args passed to crawl_links
    # 2) environment variables PROXIES and USER_AGENTS (comma-separated)
    # 3) files referenced by PROXIES_FILE / USER_AGENTS_FILE in env (newline separated)
    proxies_list = list(proxies) if proxies else _coerce_list(os.getenv("PROXIES"))
    # fallbacks from files
    if not proxies_list and os.getenv("PROXIES_FILE"):
        proxies_list = _read_list_from_file(os.getenv("PROXIES_FILE"))
    user_agents_list = list(user_agents) if user_agents else _coerce_list(os.getenv("USER_AGENTS"))
    if not user_agents_list and os.getenv("USER_AGENTS_FILE"):
        user_agents_list = _read_list_from_file(os.getenv("USER_AGENTS_FILE"))

    proxy_cycle = _make_cycle([p for p in proxies_list if p])
    ua_cycle = _make_cycle([u for u in user_agents_list if u])

    rows: List[Row] = []
    with open(links_path, "r", encoding="utf-8") as f:
        for raw in f:
            url = raw.strip()
            if not url:
                continue
            category, shortcode = classify_url(url)
            if category in ("not-instagram", "insta-page"):
                rows.append(Row(url=url, category=category))
                continue
            caption = ""
            image_urls = []
            image_text = ""
            image_count = 0
            error = ""
            post = None
            if shortcode and L:
                # rotate UA & proxy for this fetch
                try:
                    ua = next(ua_cycle)
                except Exception:
                    ua = None
                try:
                    proxy = next(proxy_cycle)
                except Exception:
                    proxy = None
                _apply_to_instaloader_session(L, ua, proxy)
                post = _fetch_post(L, shortcode)
            if post is None and category != "not-instagram":
                error = "failed to fetch (unauthenticated or invalid link)"
            else:
                try:
                    caption = (post.caption or "").strip()
                    image_urls = _gather_image_urls(post)
                    image_count = len(image_urls) if image_urls else (0 if post.is_video else 1)
                    if do_ocr:
                        image_text = _ocr_images(image_urls)
                except Exception as e:
                    error = str(e)
            rows.append(Row(
                url=url,
                category=category,
                caption=caption,
                image_urls=";".join(image_urls) if image_urls else "",
                image_text=image_text,
                image_count=image_count,
                error=error
            ))
            safe_sleep(0.5)

    fieldnames = ["url","category","caption","image_urls","image_text","image_count","error"]

    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        import csv as _csv
        w = _csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k:getattr(r,k) for k in fieldnames})
    return out_csv
