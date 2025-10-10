from __future__ import annotations
import os, csv, logging
from typing import List
from tenacity import retry, stop_after_attempt, wait_fixed

log = logging.getLogger("insta2table")

PROMPT = """You are given data from an Instagram link.
Summarize into ONE single-row Markdown table with EXACTLY these columns:
| Place | City | Country | Category | Brief Description | Social Media / Website |

If information is missing, leave that cell blank. Do not add extra rows or text.
Content:
CAPTION: {caption}
OCR_TEXT: {image_text}
URL: {url}
"""

def _get_llm():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is required for processing with Gemini.")
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", api_key=api_key)

@retry(stop=stop_after_attempt(3), wait=wait_fixed(1))
def _call_llm(llm, url: str, caption: str, image_text: str) -> str:
    prompt = PROMPT.format(url=url, caption=caption or "", image_text=image_text or "")
    resp = llm.invoke(prompt)
    text = getattr(resp, "content", None) or str(resp)
    return text.strip()

def _parse_single_row_table(md: str) -> List[str]:
    lines = [l.rstrip() for l in md.splitlines() if l.strip()]
    start = None
    for i,l in enumerate(lines):
        if l.strip().startswith("|") and "Place" in l and "Country" in l:
            start = i
            break
    if start is None or start+2 >= len(lines):
        raise ValueError("No valid markdown table header found.")
    data_line = lines[start+2] if lines[start+1].strip().startswith("|-") else lines[start+1]
    cells = [c.strip() for c in data_line.strip("|").split("|")]
    if len(cells) != 6:
        raise ValueError(f"Expected 6 columns, got {len(cells)}")
    return cells

def process_csv(in_csv: str, out_csv: str) -> str:
    llm = _get_llm()
    with open(in_csv, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out_rows = []
    for r in rows:
        url = r.get("url","" )
        caption = r.get("caption","" )
        image_text = r.get("image_text","" )
        md = _call_llm(llm, url, caption, image_text)
        try:
            cells = _parse_single_row_table(md)
        except Exception as e:
            log.warning("Parse failed for %s: %s", url, e)
            cells = ["","","","","",url]
        out_rows.append({
            "Place": cells[0],
            "City": cells[1],
            "Country": cells[2],
            "Category": cells[3],
            "Brief Description": cells[4],
            "Social Media / Website": cells[5],
        })
    fieldnames = ["Place","City","Country","Category","Brief Description","Social Media / Website"]
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in out_rows:
            w.writerow(r)
    return out_csv
