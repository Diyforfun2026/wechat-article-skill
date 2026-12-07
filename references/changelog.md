# Changelog

## 1.3.0 — 2026-12-07

Modernised for the current (Dec 2026) agent-skill ecosystem: Hermes Agent v0.23.x, OpenClaw 2026.9.x, the
Agent Skills spec, and Agent Plugins v1.

### Added

- **`tests/test_offline.py`** — 19 offline unit tests (stdlib `unittest`, no network, no third-party packages)
  covering URL normalisation, captcha-signature detection, and meta extraction.
- **`.github/workflows/validate.yml`** — CI on every push/PR: `unittest` + `compileall` across
  Python 3.9 / 3.11 / 3.12 / 3.13, plus a `SKILL.md` frontmatter validator.
- **`.github/dependabot.yml`** — weekly pip + GitHub Actions dependency updates.
- **`plugin.json`** — Agent Plugins v1 manifest so plugin managers can discover the skill.
- **`${HERMES_SKILL_DIR}` / `{baseDir}` script-path section** in `SKILL.md` and `README.md` — the
  platform-native way to resolve the skill directory, so the same file works from any install location
  with no machine-local paths baked in.
- **Tier 5 — agent-native browser escape hatch** in `SKILL.md`: if every script tier fails, fall back to the
  hosting agent's own browser tool (`browser_exec`) before asking the user for the text.
- **`## When to Use` / `## When NOT to Use`** trigger-phrase section in `SKILL.md`.
- **Explicit note** that `web_extract` is *not* a substitute for this skill (needs a third-party API key and
  has no WeChat-specific captcha handling) — the zero-third-party-API stance is the main selling point.
- **`## Verification`** section in `SKILL.md` and a `✅ 自检` section in `README.md`.
- Version and CI badges in `README.md`.

### Fixed

- **`SKILL.md` frontmatter was not portable.** The `description` was 292 chars; the agent skill index clips
  descriptions at **60 chars**, so the routing text was being truncated. Now 60 chars exactly.
- **`metadata.hermes.tags` / `related_skills` were YAML lists.** Hermes' skill loader expects
  **comma-separated strings** — a list parses to the wrong type and the tag metadata is dropped.
  Now comma-separated strings.
- **`platforms:` was missing.** Now declared as `[macos, linux]` so the skill is hidden on platforms it
  cannot run on (Windows Chrome paths differ).
- Added `compatibility` and `allowed-tools` frontmatter fields.
- Added `metadata.openclaw` block (emoji / homepage / `requires.bins`) — OpenClaw **no longer reads the
  pre-July-2026 `metadata.clawdbot` key**, so the old form would have been silently ignored.

### Changed

- `SKILL.md` — restructured: trigger section, script-path section, script-reference table, Tier 5,
  verification section, expanded install matrix (Hermes / OpenClaw / Claude Code / `npx skills`).
- `README.md` — modern install matrix, platform skill-dir token table, verification section, contributor
  checklist, ClawHub MIT-0 licence note.
- `references/changelog.md` — this entry.

### Notes for contributors

- Keep the **zero-third-party-API** design (no jina.ai, no Exa). Optional deps stay limited to
  `requests`, `curl_cffi`, `websocket-client`, and the fast path must keep working with the standard
  library alone.
- `SKILL.md` frontmatter rules enforced by CI: `description` ≤ 60 chars, `metadata.hermes.*` values are
  comma-separated strings, every `scripts/*.py` referenced in the body exists on disk.

## 1.2.0 — 2026-10-30

### Added
- **`scripts/fetch_fast.py`** — fast path: desktop-browser UA + plain `curl` + regex extraction.
  - 2–3 s per article, **zero third-party dependencies, zero Chrome launches**
  - A desktop UA makes WeChat server-render `#js_content`; the WeChat in-app UA does not
  - Supports `--title`, `--json`, `-o out.md`
  - Prints a `NOTE:` to stderr when the body is under 200 chars or a captcha marker is present —
    that is the signal to fall back to the 4-tier chain
- **`references/fast-path.md`** — why the fast path works, and the extraction-boundary trap
  (a greedy `.*` swallows ~2.9 MB of trailing WeChat UI chrome)
- **`references/pure-image-articles.md`** — the `#js_image_content` format: 5 diagnostic signals,
  a 2-second diagnosis snippet, and the honest "ask the user to send the images" workflow
- **`references/collection-article-pattern.md`** — collection article + GitHub repo handling flow
  (fetch the collection, list `examples/`, pull the README via jsdelivr, then stop)
- **`LICENSE`** — the MIT file the README badge already pointed at (it was a 404)

### Fixed
- `fetch_fast.py` extraction boundary: bounded (non-greedy) match up to `</div><script`, falling back
  to `<div class="rich_media_tool"` — the greedy version produced a body ending in several hundred
  lines of "微信扫一扫 / 赞 / 在看" UI garbage
- `fetch_fast.py` now strips WeChat-specific UI selectors (`rich_media_tool`, `qr_code_pc`,
  `reward_area`, `js_pc_qr_code`, …), the same `WX_CLEAN_SELECTORS` list the 4-tier chain uses
- `fetch_fast.py` now preserves links, images, headings and inline formatting instead of flattening
  everything to plain text

### Changed
- `README.md` — rewritten in Chinese-first bilingual form: two fetching paths, an Agent-skill
  install section, a known-limitations table, and a tag list
- `SKILL.md` — version 1.2.0; documents the fast path, the path-selection table, and the
  fast-path/fallback rule
- Repository topics set for discoverability

## 1.1.0 — 2026-06-15

### Internationalisation
- Full English translation of all user-facing documentation: `README.md`, `SKILL.md`, `references/changelog.md`, `references/wechat-anti-crawl.md`
- All Python scripts (`scripts/wechat_article.py` + 5 strategy modules) — docstrings, comments, and CLI output translated to English
- YAML frontmatter `description` in `SKILL.md` rewritten in English
- Goal: make the skill accessible to all WeChat-content developers worldwide

## 1.0.0 — 2026-06-12

### Architecture
- 4-tier fallback chain: `captcha_check` → `meta_extract` → `curl_cffi_fetch` → `sogou_search`
- Chrome headless integration: communicates via Chrome DevTools Protocol (CDP) using `websocket-client`

### Added
- **`scripts/strategies/chrome_fetch.py`**: independent Chrome instance headless fetcher
  - Launches `--headless=new` with a temporary `--user-data-dir` for isolation
  - CDP communication: navigate → wait for `Page.loadEventFired` → extra JS-render wait
  - 25s auto-kill timeout, no background processes left behind
- **Main entry `wechat_article.py`**:
  - `--no-chrome` CLI flag
  - `--json` output mode
  - `--no-content` meta-only mode
  - `--sogou` Sogou-search mode
  - Automatic Chrome fallback for CSR / captcha

### Fixed
- Fixed `captcha_check.py` false positive: the old rule `window.cgiData\s*=` would mis-flag `window.cgiDataNew` as captcha
  - Replaced with exact matches: `cap_appid\s*[:=]\s*["']?\d{6,}` + full phrase combinations

### Validation Data

| Test Scenario                     | Result                                            |
|-----------------------------------|---------------------------------------------------|
| Non-captcha articles (3 cases)    | `curl_cffi` direct, full body retrieved           |
| CSR + captcha double-restriction  | Chrome got full body (4K+ chars)                  |
| Captcha wall                      | Chrome bypass succeeded (3.9K char body)          |
| Sogou repost search               | Hit repost articles with the same title           |

### Technical Details
- **URL normalisation** (`scripts/url_normalize.py`): 9 quote/angle-bracket wrapping pairs + HTML entity decoding + force-https
- **HTML → Markdown** (`scripts/strategies/curl_cffi_fetch.py`):
  - Block elements → newlines, `<a>` → `[text](href)`, `<img>` → `![alt](src)`
  - 12 junk-tag filters (script, style, noscript, etc.)
  - 7 WeChat-specific selector removals (share notices, QR codes, toolbars, etc.)
- **Captcha detection** (7 signatures): TCaptcha JS, `cap_appid`, "环境异常" (environment abnormal), etc.
- **Sogou search** (`scripts/strategies/sogou_search.py`):
  - URL construction + UA + Referer
  - Anchor on real results via `id="sogou_vr_\d+_box_\d+"` (avoid top-nav `li` interference)
  - Image link filtering (skip `sogou_vr_\d+_img_\d+` and `article_image_*`)
  - Time field cleaning (strip `document.write(timeConvert('...'))` JS placeholders)

### Original Design Choices
- Captcha detection must run before meta (captcha pages also have `og:title`, which is meaningless)
- `fallback_urls` field: automatically search Sogou for reposts when captcha hits
- 4-tier chain order: fast (curl) → heavy (Chrome) → fallback (Sogou)

### Known Areas (Community Contributions Welcome)
- [ ] Lazy-loaded image handling (`data-src` → `src`)
- [ ] Table-to-Markdown
- [ ] Login-state cookie support
- [ ] Docker image / pip package
