from __future__ import annotations
import argparse, logging, os
from .crawler import crawl_links
from .processor import process_csv

logging.basicConfig(level=os.getenv("INSTA2TABLE_LOG","INFO"))

def crawl(argv=None):
    p = argparse.ArgumentParser(description="Crawl Instagram links -> output.csv")
    p.add_argument("--links", required=True, help="Path to links.txt (one URL per line)")
    p.add_argument("--out", default="output.csv", help="Path to write output CSV")
    p.add_argument("--no-ocr", action="store_true", help="Disable OCR")
    p.add_argument("--proxies-file", help="Path to a file with proxies (one per line)")
    p.add_argument("--user-agents-file", help="Path to a file with user agents (one per line)")
    p.add_argument("--proxy", action='append', help="Provide a proxy (can be used multiple times). Example: http://user:pass@1.2.3.4:3128")
    p.add_argument("--user-agent", action='append', help="Provide a user-agent (can be used multiple times).")
    args = p.parse_args(argv)
    proxies = None
    user_agents = None
    if args.proxy:
        proxies = args.proxy
    if args.user_agent:
        user_agents = args.user_agent
    # Files override env if provided via CLI
    if args.proxies_file:
        os.environ['PROXIES_FILE'] = args.proxies_file
    if args.user_agents_file:
        os.environ['USER_AGENTS_FILE'] = args.user_agents_file
    out = crawl_links(args.links, args.out, do_ocr=not args.no_ocr, proxies=proxies, user_agents=user_agents)
    print(out)

def process(argv=None):
    p = argparse.ArgumentParser(description="Convert output.csv to result.csv using Gemini")
    p.add_argument("--in", dest="in_csv", required=True, help="Input CSV from insta2csv")
    p.add_argument("--out", dest="out_csv", default="result.csv", help="Path to write result CSV")
    args = p.parse_args(argv)
    out = process_csv(args.in_csv, args.out_csv)
    print(out)
