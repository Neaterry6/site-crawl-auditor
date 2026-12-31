# 🕷️ Site Crawl Auditor

[![CI](https://github.com/Neaterry6/site-crawl-auditor/actions/workflows/ci.yml/badge.svg)](https://github.com/Neaterry6/site-crawl-auditor/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A polite, dependency-free crawler for **sites you own or are authorized to test**. It discovers your sitemap, audits every listed page, and reports broken pages, SEO/meta problems, and response-time behaviour — including a first-window vs last-window comparison so you can spot cache warm-up or degradation under crawl load.

Part of a small web & security testing suite by [Neaterry6](https://github.com/Neaterry6):
[web-security-checker](https://github.com/Neaterry6/web-security-checker) ·
[authorized-pentest-toolkit](https://github.com/Neaterry6/authorized-pentest-toolkit)

## ✨ Features

- **Sitemap discovery** via `robots.txt`, `/sitemap.xml`, `/sitemap_index.xml` — follows sitemap indexes and `.xml.gz`
- **Same-host only** — it never wanders onto third-party sites
- **Link/page status check** (4xx / 5xx / timeouts), response time, page weight, average + p95 latency
- **SEO/meta audit**: title, meta description, canonical link, H1 count, image `alt` text
- **First-window vs last-window latency** comparison (cache warm-up / slowdown detection)
- **JSON + CSV reports** for CI pipelines or spreadsheets
- **Deliberately bounded**: default concurrency **5** (hard cap 20), default max **200** pages, ownership confirmation prompt

## 📦 Install

Requires Python 3.10+. No third-party dependencies.

```bash
git clone https://github.com/Neaterry6/site-crawl-auditor
cd site-crawl-auditor
pip install -e .
```

## 🚀 Usage

```bash
# Audit your site (asks you to confirm ownership first)
site-crawl-auditor https://your-site.example

# Bigger crawl with reports
site-crawl-auditor https://your-site.example --max-pages 500 --concurrency 10 --json report.json --csv report.csv

# Local dev server, no sitemap
site-crawl-auditor http://localhost:3000 --no-sitemap

# CI: skip the prompt with --yes
site-crawl-auditor https://your-site.example --yes
```

| Option | Default | Description |
|---|---|---|
| `--max-pages` | `200` | Maximum pages to audit |
| `--concurrency` | `5` | Parallel requests, 1–20 (deliberately polite) |
| `--timeout` | `15` | Per-request timeout in seconds |
| `--no-sitemap` | off | Audit only the given URL, skip sitemap discovery |
| `--json FILE` | — | Write a JSON report |
| `--csv FILE` | — | Write a CSV report |
| `--yes` | off | Confirm you own / may test this site (for CI) |

Exit code is non-zero when error pages are found, so it drops straight into CI.

## 🖥️ Example output

Real run against a local demo site with one broken page:

```text
$ site-crawl-auditor http://127.0.0.1:8791 --yes

Site Crawl Auditor — http://127.0.0.1:8791
  pages: 3
  ok: 2
  errors: 1
  avg_ms: 4.6
  p95_ms: 5.5
  first_window_avg_ms: 4.2
  last_window_avg_ms: 4.0
  pages_with_issues: 3
  total_bytes: 587

Issues (first 50):
  [200] http://127.0.0.1:8791 — Title length 4 (aim 10-70); Meta description length 4 (aim 50-170); Missing canonical link; 1 image(s) missing alt text
  [404] http://127.0.0.1:8791/missing.html — HTTP 404; Missing meta description; Missing canonical link
```

## ⚖️ Responsible use

Only audit sites you own or have explicit permission to test. This is an auditor, not a load/stress or denial-of-service tool: concurrency is capped, requests identify themselves in the User-Agent, and there is no evasion, spoofing, or rate-limit bypass. See [SECURITY.md](SECURITY.md).

## 🛠️ Development

```bash
python -m unittest discover -s tests -v
```

## 📄 License

MIT © Akewushola Abdulbakri Temitope ([Neaterry6](https://github.com/Neaterry6)) — see [LICENSE](LICENSE).
