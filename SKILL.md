---
name: wechat-article
description: Fetch WeChat Official Account articles past anti-crawl.
version: 1.3.0
author: Diyforfun2026 and Hermes Agent contributors
license: MIT
compatibility: Requires Python 3.9+ and network access to mp.weixin.qq.com. Chrome is optional.
allowed-tools: Bash Read Write
platforms: [macos, linux]
metadata:
  hermes:
    tags: wechat, mp-weixin, scraper, anti-crawl, markdown, python, agent-skill
    related_skills: agent-reach, vision-analysis, summarize-pro
  openclaw:
    emoji: "📰"
    homepage: https://github.com/Diyforfun2026/wechat-article-skill
    requires:
      bins: python3
---

# WeChat Article Fetcher

A WeChat Official Account article fetcher with **two fetching paths**: a zero-dependency fast path (desktop UA + curl + regex) and a 4-tier fallback strategy. Specifically optimised for WeChat's CSR (Client-Side Rendering) and anti-bot walls.

## When to Use

Trigger phrases: "微信文章", "公众号", "mp.weixin.qq.com link", "read this WeChat article", "summarize this 公众号 article", "find WeChat articles about X".

- The user shares a `https://mp.weixin.qq.com/s/...` link and wants it read, summarised, or analysed.
- The user wants to find articles on a topic → `wechat_article.py --sogou "<keywords>"`.
- The user shares a **collection article** (N sub-links + a GitHub repo URL) → see [references/collection-article-pattern.md](references/collection-article-pattern.md); do **not** loop over every sub-link.
- The user shares a **pure-image long-graphic article** (`#js_image_content`) → headless browsers cannot read it; see [references/pure-image-articles.md](references/pure-image-articles.md).

## When NOT to Use

- Login-gated articles (no cookie support by default — the user must copy the text manually).
- Non-WeChat platforms → use `agent-reach` or a generic web tool.
- You need the *live DOM* rather than extracted markdown → use the agent's own browser tool (`browser_exec`) instead.

## Script Paths

Inside an agent, resolve the skill directory with the platform's own token — never hardcode an absolute path:

| Platform | Token | Example |
|---|---|---|
| Hermes Agent | `${HERMES_SKILL_DIR}` | `python3 ${HERMES_SKILL_DIR}/scripts/fetch_fast.py "<url>"` |
| OpenClaw | `{baseDir}` | `python3 {baseDir}/scripts/fetch_fast.py "<url>"` |
| Plain shell / CI | repo-relative | `python3 scripts/fetch_fast.py "<url>"` |

`${HERMES_SKILL_DIR}` is substituted with the absolute skill directory when Hermes loads this file; `{baseDir}` is OpenClaw's equivalent. Both tokens resolve at load time, so the same SKILL.md works from any install location.

## Script Reference

| Script | Purpose | Dependencies |
|---|---|---|
| [`scripts/fetch_fast.py`](scripts/fetch_fast.py) | Fast path — desktop UA + curl + regex. Start here. | stdlib + `curl` only |
| [`scripts/wechat_article.py`](scripts/wechat_article.py) | 4-tier fallback chain CLI | `requests`, `curl_cffi`, `websocket-client` |
| [`scripts/url_normalize.py`](scripts/url_normalize.py) | URL canonicalisation (also importable) | stdlib |
| [`scripts/strategies/captcha_check.py`](scripts/strategies/captcha_check.py) | Captcha / TCaptcha detection | stdlib |
| [`scripts/strategies/meta_extract.py`](scripts/strategies/meta_extract.py) | Meta tag extraction | stdlib |
| [`scripts/strategies/curl_cffi_fetch.py`](scripts/strategies/curl_cffi_fetch.py) | HTTP fetch + HTML→Markdown | `requests` / `curl_cffi` |
| [`scripts/strategies/chrome_fetch.py`](scripts/strategies/chrome_fetch.py) | Chrome headless via CDP | `websocket-client` + Chrome |
| [`scripts/strategies/sogou_search.py`](scripts/strategies/sogou_search.py) | Sogou repost search | `requests` |

## Table of Contents

- [When to Use](#when-to-use)
- [Script Paths](#script-paths)
- [Script Reference](#script-reference)
- [Features](#features)
- [Fast Path (recommended)](#fast-path-recommended)
- [Installation](#installation)
- [Fetching Strategy (4 Tiers)](#fetching-strategy-4-tiers)
- [Usage](#usage)
- [Output Format](#output-format)
- [API (Python Library Mode)](#api-python-library-mode)
- [Dependencies & Compatibility](#dependencies--compatibility)
- [Known Limitations](#known-limitations)
- [FAQ](#faq)
- [Verification](#verification)
- [Contributing](#contributing)
- [References](#references)

## Features

- **Fast path: full body in 2–3s** — a desktop-browser UA makes WeChat server-render `#js_content`; plain `curl` + regex extracts it with **zero dependencies and zero Chrome launches**
- **80% of articles complete in 1.5–3s** on the fallback path (curl_cffi impersonates the Chrome TLS JA3 fingerprint)
- **Automatic captcha-wall bypass** → Chrome headless first → on failure, Sogou repost search
- **CSR dynamic-rendered articles** → Chrome headless fallback fetches the post-SSR HTML (3–4 MB, with full body)
- **Structured Markdown output** (title / author / publish time / cover / body)
- **Cross AI Agent platform compatibility** — pure Python scripts, no framework lock-in (Hermes Agent / OpenClaw / Claude Code / any CLI)

## Fast Path (recommended)

`scripts/fetch_fast.py` uses a **desktop browser UA** with plain `curl` and extracts `#js_content` with regex.

**Why this works**: although WeChat renders article bodies client-side, a request carrying a desktop UA usually receives the body already server-rendered as static HTML. That means no `curl_cffi`, no Chrome process, no 8–12 second launch penalty.

**Critical**: the UA must be a *desktop* browser UA. A WeChat in-app browser UA usually yields a CSR-empty `#js_content` and forces a Chrome fallback.

```bash
# Print body to stdout
python3 scripts/fetch_fast.py "https://mp.weixin.qq.com/s/abc"

# Title only
python3 scripts/fetch_fast.py "https://mp.weixin.qq.com/s/abc" --title

# JSON output
python3 scripts/fetch_fast.py "https://mp.weixin.qq.com/s/abc" --json

# Write to a Markdown file
python3 scripts/fetch_fast.py "https://mp.weixin.qq.com/s/abc" -o article.md
```

**Fallback rule**: if the extracted body is **< 200 chars** (CSR-empty) or the page contains captcha markers (`环境异常` / `完成验证后即可继续访问`), switch to `wechat_article.py` (the 4-tier chain). `fetch_fast.py` prints a `NOTE:` line to stderr in both cases.

**Extraction boundary**: the script uses a non-greedy match up to `</div><script`, falling back to `<div class="rich_media_tool"`. A greedy `.*` would swallow the ~2.9 MB of "微信扫一扫 / 点赞 / 在看" chrome that trails the article — always use a bounded match.

## Installation

### Dependencies

The **fast path needs nothing** — it shells out to `curl` and uses only the Python standard library. The 4-tier chain adds:

| Dependency        | Version       | Purpose                                                  |
|-------------------|---------------|----------------------------------------------------------|
| Python            | 3.9+          | Runtime                                                  |
| `requests`        | any           | Fallback HTTP fetcher                                    |
| `curl_cffi`       | any           | Primary HTTP fetcher (impersonates TLS JA3 fingerprint)  |
| `websocket-client`| any           | Chrome DevTools Protocol (CDP) communication             |
| Google Chrome / Chromium | 148+ | **Optional** — only needed for captcha/CSR articles      |

### Install as an Agent Skill

The repository root **is** the skill (a flat, single-skill layout), so every install method below works:

```bash
# Hermes Agent — from GitHub
hermes skills install https://github.com/Diyforfun2026/wechat-article-skill

# Hermes Agent — manual (repo-relative target)
git clone https://github.com/Diyforfun2026/wechat-article-skill.git \
  ~/.hermes/skills/research/wechat-article

# OpenClaw
openclaw skills install https://github.com/Diyforfun2026/wechat-article-skill
# or: git clone ... ~/.agents/skills/wechat-article

# Claude Code
git clone https://github.com/Diyforfun2026/wechat-article-skill.git \
  ~/.claude/skills/wechat-article

# Any CLI / npx skills
npx skills add Diyforfun2026/wechat-article-skill
```

Then install the optional Python dependencies **only if you need the 4-tier chain**:

```bash
pip install requests curl_cffi websocket-client
```

Chrome is optional. Without it, captcha- and CSR-limited articles cannot be fully fetched — however meta info (title / author / time / cover) is always available.

### Which path to use

| Situation | Path |
|---|---|
| Default / unknown | `fetch_fast.py` first, fall back on `< 200 chars` or a captcha marker |
| Known captcha wall or CSR-heavy articles | `wechat_article.py` directly |
| Only need title / author / timestamp | `wechat_article.py --no-content` |
| Need repost links | `wechat_article.py --sogou "<title>"` |
| Chrome fallback also blocked | fall back to the agent's own browser tool (`browser_exec`) |

## Fetching Strategy (4 Tiers)

```
URL → captcha_check (must run before meta)
  ├─ Captcha → Chrome headless first
  │             └─ Still blocked → Sogou repost search
  └─ No captcha → meta extraction
       └─ CSR body empty (body < 200 chars) → Chrome headless fallback
            └─ Chrome also fails → meta retained, body empty
```

**Key insights**:
- WeChat article body is **CSR dynamic-rendered** → the `#js_content` you get from curl is often empty
- But **meta tags (`og:title`, `og:description`, `og:image`, `publish_time`) are always readable**
- For captcha-blocked articles → search Sogou for reposts with the same title, aggregated into `fallback_urls`
- Chrome headless fetches the full post-SSR HTML (3–4 MB) in **8–12s**

### Strategy Details

#### Tier 0: Captcha Detection (must run first)
- 7 signature matches: TCaptcha JS, `cap_appid`, "环境异常" (env abnormal), "请输入验证码" (enter captcha), "访问频繁" (frequent access), etc.
- **Why before meta**: captcha pages also have `og:title` (an unhelpful captcha-page title), which must be filtered out

#### Tier 1: Meta Extraction (always succeeds)
- Parse HTML meta tags: `og:title`, `og:description`, `og:image`, `og:article:author`, `og:article:published_time`
- Account name extracted from `<strong class="profile_meta_nickname">`
- **Never fails** — even when captcha and Chrome both fail, meta provides at least the title and summary

#### Tier 2: Curl Fetch (fastest)
- **Prefers `curl_cffi`**: impersonates Chrome 120's TLS JA3 fingerprint, bypasses most Cloudflare/WeChat anti-bot
- Falls back to `requests` (sufficient in many cases)
- 1.5–3s for non-captcha articles; body may be empty (CSR limitation)

#### Tier 3: Chrome Headless Fallback (heaviest but most accurate)
- Launches an independent Chrome instance (`--headless=new`) with a temporary `--user-data-dir` for isolation
- Navigates via Chrome DevTools Protocol (CDP), waits for render, retrieves DOM
- Use cases:
  - Captcha bypass (80%+ success rate)
  - CSR body fetching (when curl can't get `#js_content` content)
- Each call starts and cleans up — **no background processes left behind**
- 25s auto-kill timeout

#### Tier 4: Sogou Repost Search (last resort)
- When captcha wall is unbreakable, search Sogou WeChat Search by article title
- Returns a list of reposts with the same title (including `publisher`, `summary`, `publish_time`)
- **Limitation**: Sogou redirect links cannot be automatically resolved to `mp.weixin.qq.com` URLs (server-side encryption + anti-spider). The user must manually click the Sogou link to reach the original.

#### Tier 5: Agent-native browser tool (escape hatch)

If every tier above fails, use the **hosting agent's own browser tool** rather than giving up. In Hermes Agent that is `browser_exec`:

```
new_tab("https://mp.weixin.qq.com/s/<ID>")   # open
wait_for_load()                               # let JS render
js("document.querySelector('#js_content')?.innerText")   # read the live DOM
```

This renders in a real (non-headless-shell) browser and can recover pages that a headless Chrome instance is blocked on. It is **not** a replacement for the tiers above — a generic browser has no WeChat-specific captcha handling, so it still gets blocked on hard walls. Use it as the last attempt before asking the user for the text.

> Note: `web_extract` is **not** a substitute for this skill. It requires a third-party API key (`EXA_API_KEY` / `PARALLEL_API_KEY` / `FIRECRAWL_API_KEY` / …) and has no WeChat-specific UA or captcha handling, so it is blocked by the same anti-crawl walls this skill exists to work around. This skill deliberately has **zero third-party API dependencies**.

## Usage

### Fetch a Single Article

```bash
# Default mode (Chrome fallback auto-enabled)
python3 scripts/wechat_article.py "https://mp.weixin.qq.com/s/abc"

# Disable Chrome (curl_cffi + Sogou only, faster but no body)
python3 scripts/wechat_article.py --no-chrome "https://mp.weixin.qq.com/s/abc"

# Meta-only (fastest, for summary-only use cases)
python3 scripts/wechat_article.py --no-content "https://mp.weixin.qq.com/s/abc"
```

### JSON Output

```bash
python3 scripts/wechat_article.py --json "https://mp.weixin.qq.com/s/abc" | jq .
# Key fields: method (curl_cffi/chrome_headless), chrome_used (bool), content_chars
```

### Sogou Repost Search (bypass captcha)

```bash
python3 scripts/wechat_article.py --sogou "article title keywords"
# Output: list with Sogou redirect links (user must click to reach the original)
```

### Batch Processing

```bash
cat urls.txt | while read url; do
  python3 scripts/wechat_article.py "$url" > "out_$(date +%s).md"
done
```

## Output Format

```markdown
# Article Title

**Publish Time**: 2026-06-10
**Account**: Account Name
**Original Link**: https://mp.weixin.qq.com/s/abc
**Cover**: https://mmbiz.qpic.cn/...
**Method**: curl_cffi

---

> Article summary (og:description)

[Body in Markdown (may be empty when CSR-limited)]

## Possible Repost Links (Sogou)
- [Repost Title](https://weixin.sogou.com/link?url=...)
```

## API (Python Library Mode)

```python
from scripts.wechat_article import fetch_article

result = fetch_article(
    "https://mp.weixin.qq.com/s/abc",
    want_content=True,      # Fetch body?
    timeout=15,              # curl timeout (seconds)
    use_chrome=True,         # Enable Chrome fallback when body is empty
)

print(f"Success: {result.success}")
print(f"Method: {result.method}")
print(f"Title: {result.title}")
print(f"Account: {result.account}")
print(f"Publish Time: {result.publish_time}")
print(f"Body: {result.content_md[:200]}...")
```

## Dependencies & Compatibility

| Environment | Compatibility                                                  |
|-------------|----------------------------------------------------------------|
| macOS       | ✅ Fully supported (Chrome headless + curl_cffi)               |
| Linux       | ✅ Chromium/Chrome required to enable headless fallback        |
| Windows     | ⚠️ Theoretically works (untested)                              |
| Docker      | ⚠️ Needs `--no-sandbox` flag (built-in)                        |

### Fetching Path Latency

| Path                       | Latency  | Success Rate       | Notes                                  |
|----------------------------|----------|--------------------|----------------------------------------|
| `curl_cffi` (direct)       | 1.5–3s   | ~80% no-captcha    | Body may be CSR-empty                  |
| Chrome headless            | 8–12s    | >95%               | Includes launch + JS render            |
| Sogou repost search        | 1–2s     | ~80%               | Hit not guaranteed                     |

### Python Version Compatibility

| Feature                              | 3.9+ | 3.8                | <3.8 |
|--------------------------------------|------|--------------------|------|
| `from __future__ import annotations` | ✅   | ✅                 | ❌   |
| `dataclasses`                        | ✅   | `pip install dataclasses` | ❌ |
| `urllib.request`                     | ✅   | ✅                 | ✅   |
| `websocket-client`                   | ✅   | ✅                 | ✅   |

> **Python 3.9+ recommended**

## Known Limitations

| Scenario                              | Description                                                            | Workaround                                                       |
|---------------------------------------|------------------------------------------------------------------------|------------------------------------------------------------------|
| Pure-image articles (`#js_image_content`) | The whole article is long images; the body exists only inside the WeChat in-app WebView | No headless browser can read it — ask the user to save the images and OCR them. See [references/pure-image-articles.md](references/pure-image-articles.md) |
| Captcha wall ("环境异常" / environment abnormal) | Meta is empty                                                          | Chrome bypass (80%+ pass) → on failure → Sogou repost            |
| CSR dynamic rendering                 | `curl` returns empty `js_content`                                      | Chrome headless fetches post-SSR HTML                             |
| Video / audio embeds                  | Turndown simplifies to `<video>`/`<audio>` tags                        | Markdown renderer must support them                               |
| Lazy-loaded large images              | `data-src` not resolved                                                | To be optimised                                                  |
| 24h view count limit                  | Old articles lack `publish_time` field                                 | Only `og:title`/`description` reliable                           |
| Sogou redirect links                  | Not `mp.weixin.qq.com` URLs                                            | User must click the link manually                                 |

## FAQ

### Q: Why not just use jina.ai / r.jina.ai?
jina.ai may be unreachable due to IPv6 routing issues in some networks. This tool has zero external service dependencies — fully self-hosted.

### Q: Do I need to log in to WeChat?
No. The current version doesn't implement login state. If login-gated article support is needed in the future, you can export cookies via Chrome to a `wechat.cookies` file to enable it.

### Q: Will Sogou search get my IP rate-limited?
Sogou has rate limiting. Recommend no more than 5 QPS, with at least 2s sleep between calls. The code already includes rate-limit detection (captcha / security verification / "访问过于频繁" / too-frequent access); on hit, it returns an empty result.

### Q: Can I run it without Chrome?
Yes. With the `--no-chrome` flag, articles behind captcha or limited by CSR cannot have their body fetched, but meta info (title, author, time, cover) is always available. The fast path (`scripts/fetch_fast.py`) never uses Chrome at all.

### Q: What is the "fast path" and when should I use it?
`scripts/fetch_fast.py` sends a desktop-browser UA with plain `curl`; WeChat then server-renders `#js_content` and a regex extracts it — 2–3 s, zero dependencies, no Chrome launch. Use it by default and fall back to the 4-tier chain when it prints a `NOTE:` (body under 200 chars, or a captcha marker was found). Details in [references/fast-path.md](references/fast-path.md).

### Q: The article body ends with WeChat UI garbage ("微信扫一扫 / 赞 / 在看") — why?
The extraction boundary was greedy and swallowed the ~2.9 MB of chrome that trails the article. Use a bounded match: non-greedy up to `</div><script`, falling back to `<div class="rich_media_tool"`, then strip the `WX_CLEAN_SELECTORS` list. See [references/fast-path.md](references/fast-path.md).

## Verification

Offline checks — no network, no third-party packages. Run from the repo root:

```bash
# 1. Unit tests (stdlib unittest, no network)
python3 -m unittest discover -s tests -v

# 2. Syntax check every script
python3 -m compileall -q scripts/

# 3. Sanity check the URL normaliser
python3 scripts/url_normalize.py
```

Live smoke test (needs network):

```bash
# Should print the article title; body may be empty for CSR-only articles
python3 scripts/fetch_fast.py "https://mp.weixin.qq.com/s/<ID>" --title
```

## Contributing

Issues and PRs are welcome! Areas worth focusing on:

- [ ] Lazy-loaded image handling (`data-src` → `src`)
- [ ] Table-to-Markdown conversion
- [ ] Docker image / pip package
- [ ] More anti-crawl strategy adapters
- [ ] Native image extraction for pure-image articles

Contributors: keep the **zero-third-party-API** design (no jina.ai, no Exa) — that is this skill's main advantage over the alternatives. Optional deps are limited to `requests`, `curl_cffi`, and `websocket-client`, and the fast path must keep working with the standard library alone.

### Before you open a PR

```bash
python3 -m unittest discover -s tests -v   # tests must pass
python3 -m compileall -q scripts/          # no syntax errors
```

CI runs the same two commands on every push.

## References

- [references/fast-path.md](references/fast-path.md) — fast-path mechanics and the extraction-boundary trap
- [references/wechat-anti-crawl.md](references/wechat-anti-crawl.md) — captcha signatures and meta extraction
- [references/pure-image-articles.md](references/pure-image-articles.md) — the `#js_image_content` format and how to handle it honestly
- [references/collection-article-pattern.md](references/collection-article-pattern.md) — collection article + GitHub repo handling flow
- [references/changelog.md](references/changelog.md) — version history
