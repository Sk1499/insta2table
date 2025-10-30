# Changelog

## [0.1.0] - Initial release
- First public release with two CLI commands:
  - `insta2csv` (crawl links -> output.csv)
  - `insta2table` (process via Gemini -> result.csv)
## [0.1.1] - 2025-10-30
- Fix: robust classify_url (handles /<user>/p/<id>)
- Feature: add image_count for carousel posts
- Feature: rotating proxies & user-agents via CLI/env
