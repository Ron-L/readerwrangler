Surveyed: 2026-12-01
Next due: 2026-12-29

# Tools for Claude worth using in ReaderWrangler — survey

_Skills, plugins, tool servers and agent-driven CLI tools appear faster than Claude's training data keeps up with, so
this survey is re-run every 4 weeks (Ron, 2026-11-03). The two lines above are the reminder's only state: the
`survey-check.py` hook (local tooling) raises a refresh once "Next due" is reached; `/tool-survey` re-runs it; "not now"
moves "Next due". Installing anything is Ron's call — read it and pin an exact version first._

**Second run, 2026-12-01** — written by a research agent from the registries, the GitHub API and each tool's own pages;
two new sections this run (8: a fresh AI reviewer per change; 9: word-list checks). **Claude checked against primary
sources:** the versions and dates of @playwright/cli, Playwright (PyPI), axe-core, @axe-core/playwright, ESLint,
eslint-plugin-react-hooks, typescript, typescript-language-server, @cspell/eslint-plugin and both Cloudflare Vitest
packages (npm/PyPI registries), Vale v3.29.0 and Earshot v1.0.0 (GitHub releases); that TypeScript 7.0.2 ships only a
`tsc` command (no server for the language plugin — so pin 6.0.3); Anthropic's headless docs on `--bare` (skips CLAUDE.md,
hooks and memory; **doesn't use the subscription — needs an API key**; without it, a scripted run in the RW folder runs
RW's hooks); Vale's README ("Nothing leaves your machine"; the repository moved to `vale-cli/vale`); the cspell plugin's
`checkStrings` / `checkJSXText` / `flagWords` with suggestions. **Not checked (UNVERIFIED):** `/security-review` failing
without an `origin` remote, ultrareview's prices, Earshot's and HyperFrames' own claims.

**RW's decision on section 9 (2026-12-01):** keep RW's own anti-glossary test (`test/visible_text.py` + a word list) —
cspell flags single words only (RW's list is mostly phrases: "Channel ID", "open source", "no cloud storage"), and
neither tool has a count that can only go down (Retiring) or a record of reviewed sentences (Watched).

---

## Changed since 2026-11-03

**New tools worth listing**
1. **`/code-review` is now an effort-levelled bundled skill.** It runs in your own session (`low`…`max`), takes
   `--fix`, `--comment` and `--max-findings`, and runs in the foreground under `claude -p`. Its `ultra` level is a paid
   cloud review. `/simplify` now means "cleanup only"; it was renamed in v2.1.147. This matters for the new section 8.
2. **`claude-security` plugin** (official, v0.13.1, 2026-11-25). It is an in-session multi-agent security scanner with
   "scan changes", triage and patch suggestions. Its scans are long and use many tokens, and it reports usage counts
   through Claude Code telemetry.
3. **Vale's own "AI review" guide** and **`@cspell/eslint-plugin`**, both for section 9. Vale checks comments only in
   JS. The cspell ESLint plugin checks **string literals, template strings and JSX text**, and its `flagWords` take a
   suggested replacement (`word->replacement`).
4. **HyperFrames** (HeyGen, 0.10.4) turns HTML into MP4 with Claude skills. It has 93.9k stars in under 9 months, which
   is a hype signal, and telemetry on by default (opt-out exists, and it has had opt-out leaks). **WATCH** only.
5. **Platform:** "Skills over MCP" is in beta (Claude Code 2.1.332, 2026-11-25, per third-party coverage, UNVERIFIED).
   Bundled `/verify` and `/run` skills drive your app to confirm a change.

**New versions (material ones)**
- Playwright CLI 0.1.23 → **0.1.25** (2026-11-18). Video now records the whole viewport in headless Chrome and Edge. It
  adds `attach --extension` to drive your **logged-in** browser, which RW should not use.
- Playwright Python 1.64.1 → **1.65.2** (2026-11-14).
- Chrome DevTools MCP 1.12.0 → **1.14.0** (2026-11-24). It adds network mocks and logpoints. Telemetry now sends startup
  events "directly from the server process", and the opt-outs are unchanged.
- Earshot 0.4.0 → **1.0.0** (2026-11-20). `earshot make` renders sounds from words with **no model and no network**,
  from public-domain/CC0 recordings that are credited per file. This answers the baseline's UNVERIFIED sound-bank
  license question.
- FFmpeg 9.0.2 → **9.0.3** (2026-11-28) on the 9.0 line; **9.1 "Gauss"** came out 2026-11-20.
- axe-core and `@axe-core/playwright` 4.14.0 → **4.14.1**. ESLint 10.14 → **10.16.0**. ast-grep 0.51.1 → **0.51.3**.
  Remotion 4.0.540 → **4.0.548**. whisper.cpp 1.9.5 → **1.9.6**. agent-browser → **0.45.0** (adds a Firefox engine).
  knip → 6.49.0. Wrangler → 4.170.0.

**Verdicts or notes that moved**
- **typescript-lsp: pin `typescript@6.0.3`, not `latest`.** npm `latest` is now **7.0.2**, the native compiler, and its
  package has **no `main` (API) entry**. typescript-language-server 6.x added a notice for "typescript with no tsserver
  API found". The baseline's install line (`npm i -g typescript-language-server typescript`) would now pull 7.0.2. That
  failure is my inference from the package metadata and the changelog; confirm it on install.
- **Workers Vitest:** `@cloudflare/vitest-pool-workers` is now formally **deprecated on npm**. Use
  `@cloudflare/vitest-plugin` 1.10.2.
- **Wrangler telemetry** now also reports *whether an AI coding agent ran the command and whether Cloudflare skills are
  installed*. Until 4.128.0, opting out still triggered a GitHub lookup for that field. Wrangler also offers to
  **update** skills it installed (`WRANGLER_NO_SKILLS_UPDATE_PROMPTS=true` stops it). The opt-out advice stands; pin ≥
  4.128.0.
- **Earshot** stays **USE WHEN**, now with more confidence: version 1.0, a clear license for what it renders, and
  `make` works offline. Still young (created 2026-10-15, 6.2k stars).
- **security-guidance** stays **USE WHEN**, but its README now spells out the cost and the data. Each Stop-hook review
  sends the diff hunks and the diff's file contents to the newest Opus. Its own example costs ~$0.19 per review. **With
  a claude.ai sign-in, setting `DISABLE_TELEMETRY` or `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` silently turns its LLM
  reviews off.**
- **`eslint-plugin-jsx-a11y`** was considered and rejected (**SKIP**). Its last release is 6.10.2 (2024-10) and its peer
  range stops at ESLint 9.

**Gone or deprecated**
- `@cloudflare/vitest-pool-workers` (deprecated, see above).
- `alex` (prose linter) has had no release since 2023-08-18 and no push since 2024-11. Listed in section 9 as SKIP.
- The `anthropics/claude-code-security-review` GitHub Action still pins `claude-opus-4-1-20250805` by default, a model
  now retired on the first-party API (pricing page), and its last push was 2026-02-11. Treat it as unmaintained.

---

## Summary: top recommendations (updated)

1. **Browser driver: Playwright CLI 0.1.25 + its skills.** **USE NOW** (unchanged). Never `attach --extension` to the
   real signed-in browser.
2. **Scripted video takes: Playwright Python 1.65.2 `page.screencast`.** **USE WHEN** shooting the reel (unchanged).
3. **Accessibility: axe-core 4.14.1** via Python Playwright, plus scripted keyboard walks. **USE NOW** (unchanged).
4. **Code quality: ESLint 10.16 + react-hooks 7.1.1**, plus **typescript-lsp with `typescript@6.0.3` pinned**. **USE
   NOW**.
5. **NEW: a fresh AI reviewer per alpha/release.** Recommended: a Python `tools/` script that runs **`claude -p
   "/code-review <level> <range>" --output-format json`** at the **alpha commit and at release** (not in pre-commit, as
   it takes minutes). It runs locally on Windows, uses the subscription, and sends the diff plus the files it reads to
   Anthropic, the same as a normal session. Keep **ultrareview** (cloud, $5–25 after 3 free runs) for big relay/crypto
   releases, Ron's call each time.
6. **NEW: retiring-words check.** **`@cspell/eslint-plugin`** with `flagWords: ["old->new"]` on JS string literals and
   JSX text (fits the ESLint chokepoint). **Vale 3.29** with a `reject.txt` vocabulary or `substitution` rules on
   HTML/Markdown, **and on the output of RW's own `test/visible_text` extractor through stdin**. Both are local-only.
7. **Video: Remotion 4.0.548 or FFmpeg 9.0.3**, plus **Earshot 1.0** for sound. **USE WHEN** making the reel.
8. **The caution for every agent tool still holds.** Whatever the agent sees goes to the model. Use the demo library
   only, never the real library or an amazon.com tab.

---

## 1. Browser automation and testing an agent can drive

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **Playwright CLI + skills**: https://github.com/microsoft/playwright-cli (npm `@playwright/cli`) | Shell commands for click/drag/hover/keys, `snapshot`, `screenshot`, tracing, **`video-start --cursor --fps`**, `video-chapter`, `video-show-actions`, `show --annotate`. `playwright-cli install --skills` writes `.claude/skills`. New in 0.1.24/0.1.25: full-viewport video in new headless mode, `locateOnlyVisible`, `attach --extension=chrome` to drive your signed-in browser, `redactUrlParams`. | First npm 2026-01-26; **0.1.25 (2026-11-18)**; repo 15.6k stars, pushed 2026-11-30; still 0.x. | Apache-2.0 | No telemetry documented (README). An npm update check runs (it now honors npm registry config). Snapshots and screenshots go to the model. | Node + global npm; browsers or installed Chrome/Edge; `install-browser ffmpeg` for video. | **USE NOW**. Pin `0.1.25`. **Never use `attach --extension`**: it reaches the signed-in Amazon profile. |
| **Playwright library (Python)**: https://playwright.dev/python/docs/api/class-screencast (PyPI `playwright`) | The full scripting library. `page.screencast` (chapters, HTML overlays, cursor, fps) makes WebM takes. RW already uses it for screen tests. | **1.65.2 (2026-11-14)**. 1.65 adds Bun support, the `failures` reporter and test locks (mostly test-runner features). Chromium 159. | Apache-2.0 | None documented. | Already installed in RW. | **USE WHEN** shooting reel takes. Bump the pin deliberately (1.65 changes `test.skip()` signatures in the JS runner only). |
| **Chrome DevTools MCP**: https://github.com/ChromeDevTools/chrome-devtools-mcp | Agent bridge to Chrome: input tools, console, network (now including service workers), **network mocks**, **logpoints**, performance traces, `lighthouse_audit`, screencast; ships a Claude plugin and an `inspect-in-devtools` skill. | **1.14.0 (2026-11-24)**; 60k stars; releases about every 2 weeks. | Apache-2.0 | **Yes, by default:** Google usage statistics (`--no-usage-statistics`, or `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS` / `CI` set); CrUX URL lookups (`--no-performance-crux`); update check (`CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS`). | Node + Chrome. | **USE WHEN** chasing load time or running a Lighthouse pass, always with the three opt-outs (unchanged). |
| **agent-browser** (Vercel Labs): https://github.com/vercel-labs/agent-browser | A Rust CLI over CDP, now also Firefox via WebDriver BiDi (0.45), with `@eN` refs, screenshots, `record`, a dashboard live view. Native Windows x64 binary. | npm first 2026-01-11; **0.45.0 (2026-11-25)**; 54.9k stars in 11 months. | Apache-2.0 | README doesn't mention telemetry (UNVERIFIED either way). | npm + Chrome for Testing. | **WATCH**. It overlaps Playwright CLI, and its star growth still outruns its docs. |

_Also checked, verdict unchanged:_ **Playwright MCP** 0.0.86 (2026-11-18): **SKIP** while the CLI exists. **Claude in
Chrome**: **SKIP for RW**, since it uses the real signed-in profile. **Anthropic `webapp-testing` skill**: **SKIP**,
though its `with_server.py` start/stop pattern is still worth copying.

## 2. Video assembly and sound (20–30 s sizzle reel)

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **Remotion** + agent skills: https://www.remotion.dev/docs/ai/skills | React components rendered to MP4, with official skills. | **4.0.548 (2026-11-30)**; 77k stars. LICENSE still says "In Remotion 5.0, the license will slightly change" (no date). | Remotion License: free for individuals and ≤3-employee companies. | Unchanged: server/CLI rendering reports **only when a license key is set**; client-side rendering always reports (telemetry page re-read). | Node project + headless Chrome download. | **USE WHEN** the reel needs animated titles or zooms. Render with the CLI and no key. |
| **FFmpeg**: https://ffmpeg.org/download.html (Windows builds: gyan.dev) | Trim, concat, crossfades, WebM→MP4, music ducking, burned-in captions. | **9.1 "Gauss" (2026-11-20)**; **9.0.3 "Lei" (2026-11-28)**. Ron's PATH already has a winget gyan.dev 9.0.2 build (and an older 8.1.1). | LGPL/GPL | None. | Folder of exes. | **USE WHEN** assembling. Stay on the 9.0.x point release (9.0.3) unless 9.1 is needed. |
| **Earshot**: https://github.com/Leonxlnx/earshot | "Ears for coding agents": describe, rank and check sound against cuts. **1.0 adds `earshot make "<words>"`** (922 designs, rendered on CPU with no audio model and no network), `earshot build` (recipes from recorded parts) and `--set ui\|film`; the 0.4 `launch` kit is kept. | Created 2026-10-15; **v1.0.0 (2026-11-20)**; 6.2k stars; last push 2026-11-22. Install: `uv tool install "earshot[mcp] @ git+…"` (from git, not PyPI). | MIT code. **What you render is yours, "free for any use, commercial too, without credit".** The learned sounds come from CC0/public-domain recordings, credited in `CREDITS.md`. | `make`/`sfx`/`kit`: none. The `listen` features download ~1.1 GB of models from Hugging Face once (`EARSHOT_OFFLINE=1` after). **`llm` uploads audio to Gemini** only with your own key + `--yes-upload`. | git install + venv + CPU torch (Windows path shown in its README); 2.2 GB on disk for the listening models. | **USE WHEN** syncing sound to cuts. Pin the `v1.0.0` tag or a commit, and never set a Gemini key. |
| **HyperFrames** (HeyGen): https://github.com/heygen-com/hyperframes (npm `hyperframes`) **NEW** | HTML/CSS/JS turned into deterministic MP4 by a CLI, with Claude skills (`npx skills add heygen-com/hyperframes`) and a `/remotion-to-hyperframes` skill. Optional cloud render and share. | npm first 2026-03-23; **0.10.4 (2026-11-30)**; **93.9k stars in under 9 months** (hype signal). | Apache-2.0 | **Telemetry on by default.** Opt out with `hyperframes telemetry disable` / `HYPERFRAMES_NO_TELEMETRY=1` / `DO_NOT_TRACK=1`. PRs #4500 and #5490 fixed cases where the opt-out was ignored (Studio, media-use). After `auth login` usage is tied to your HeyGen account. Telemetry details are from search snippets and PR titles: UNVERIFIED in docs. | Node 22.19+ + FFmpeg. | **WATCH**. It overlaps Remotion, telemetry is on by default and its opt-out has leaked before. Revisit only if Remotion proves too heavy. |
| **whisper.cpp**: https://github.com/ggml-org/whisper.cpp | Local speech-to-text with word timestamps. | **v1.9.6 (2026-11-23)**; 55.7k stars. The v1.9.6 release lists **no prebuilt assets** (API). | MIT | None after the model download. | Build with MSVC or use Remotion's installer. | **USE WHEN** the reel has a voice-over; likely not needed (unchanged). |
| **Music and SFX sources**: Pixabay / Freesound | As in the baseline: prefer Freesound CC0 (or CC-BY with credits), avoid CC-BY-NC, and record the URL and license per track. Earshot 1.0 now covers most UI and foley SFX without downloads. | — | Per item | Download only. | — | **USE WHEN** (unchanged). |

_Also checked:_ **claude-code-video-toolkit** (Digital Samba): now versioned (**v0.31.0, 2026-11-29**), 2.9k stars, MIT,
still cloud-first (ElevenLabs, Modal/RunPod). **WATCH / borrow ideas** only. **faster-whisper** 1.2.1 (2025-10-31):
**SKIP**.

## 3. Accessibility checking an agent can run

| Tool | What it does | Maturity | License | Data off the PC | Footprint | Verdict |
|---|---|---|---|---|---|---|
| **axe-core** + **`@axe-core/playwright`**: https://github.com/dequelabs/axe-core | An in-page rules engine (contrast, names, ARIA, landmarks). Vendor claim: about 57% of WCAG issues found automatically. | **4.14.1** (axe-core 2026-11-16; `@axe-core/playwright` 2026-11-24, now needs Node ≥22.12); 7.9k stars. | MPL-2.0 | None documented. | Inject `axe.min.js` from Python Playwright (no Node needed). | **USE NOW** (unchanged): an axe pass over each main screen and dialog of the demo library. |
| **Keyboard-focus checks** (scripted Playwright) | Tab/Shift+Tab walks with focus screenshots, plus focus-order and Esc assertions. | — | — | None. | — | **USE NOW** (unchanged): no tool automates focus order. |
| **Lighthouse**: https://github.com/GoogleChrome/lighthouse | Accessibility, performance and best-practice scores. Axe is underneath for accessibility. | **13.6.0 (2026-10-27)**, unchanged; 31k stars. `@lhci/cli` 0.16.1. | Apache-2.0 | Opt-in error reporting only (baseline; not re-read). | npm, or via DevTools MCP. | **USE WHEN** doing performance or a pre-launch audit (unchanged). |

_Also checked:_ **Deque Axe MCP Server**: paid and cloud-tied. **SKIP** (unchanged). **`eslint-plugin-jsx-a11y`**
6.10.2: last release 2024-10, peer range ESLint ≤9, so it can't join an ESLint 10 setup. **SKIP**. **html-validate**
11.24.0 (2026-11-29, MIT, Node 22.22+): an offline HTML validator with accessibility rules for the static pages
(`index.html`, `security.html`). **WATCH**: README not read, so its rules and telemetry are UNVERIFIED. **pa11y**
10.0.0 (LGPL-3.0): another axe/htmlcs runner. **SKIP**, since axe via Playwright covers it.

## 4. Screenshots and user-guide generation

| Tool | What it does | Verdict |
|---|---|---|
| **Playwright** (Python shot-list script, or CLI `screenshot`) + injected overlay or `screencast.show_overlay(html)` | Element or full-page shots at 2×, annotated by injected callouts, regenerated from the demo library each release. Chrome DevTools MCP 1.14 adds transparent screenshots, which is handy for guide art. | **USE WHEN** writing the user guide (unchanged). One shot-list script is the anti-staleness mechanism. |

_Also checked:_ **shot-scraper** 1.12 (2026-09-14): **SKIP**, a thin layer over Playwright (unchanged).

## 5. Code quality on a 20k-line single JS file

| Tool | What it does | Maturity | License | Data off the PC | Verdict |
|---|---|---|---|---|---|
| **ESLint** (`no-use-before-define`, `no-undef`, `no-unused-vars`) + **`eslint-plugin-react-hooks`**: https://eslint.org | Same-scope temporal-dead-zone reads, undefined names, dead locals, plus rules-of-hooks and exhaustive-deps. | ESLint **10.16.0 (2026-11-27)**; react-hooks **7.1.1 (2026-04-17)**, unchanged, with a peer range that includes ESLint 10. | MIT | None. | **USE NOW** as a commit-hook ratchet (unchanged). It's also the natural home for the section-9 string checks. |
| **typescript-lsp plugin** (official): https://github.com/anthropics/claude-plugins-official/tree/main/plugins/typescript-lsp | Go-to-definition, find-references and diagnostics for `.js/.jsx`. | Official. The README still says `npm install -g typescript-language-server typescript`. | Apache-2.0 | None. | **USE NOW, with a changed install:** `typescript-language-server@6.1.0` (needs Node ≥22.22.2) **+ `typescript@6.0.3`**. npm `latest` is 7.0.2 (the native compiler, no `main` API entry), so the bare command above would likely break the server. That is inferred: verify on install. |
| **ast-grep**: https://github.com/ast-grep/ast-grep | Structural search and rewrite by syntax pattern. | **0.51.3 (2026-11-16)**; 16.8k stars. ast-grep MCP still experimental (503 stars). | MIT | None. | **USE WHEN** lifting pieces out of the giant component or doing class-of-sites combs (unchanged). CLI, not MCP. |

_Also checked:_ **ESLint MCP** 0.3.17: **SKIP** (unchanged). **code-modernization** plugin: **WATCH** (unchanged; it
fans out to many agents). **knip** 6.49.0: **SKIP** until there's a module graph.

## 6. Cloudflare Workers, bookmarklets and extensions

| Tool | What it does | License | Data off the PC | Verdict |
|---|---|---|---|---|
| **Cloudflare Skills**: https://github.com/cloudflare/skills | Agent skills (wrangler, workers-best-practices, durable-objects, agents-sdk…). The plugin route (`/plugin install cloudflare@cloudflare`) **still installs Cloudflare's MCP server too**. 3.6k stars, pushed 2026-11-25. | Apache-2.0 | The skills are local text. The bundled MCP talks to your account (OAuth). | **USE WHEN** doing the relay worker release (unchanged): copy the skill folders or use `npx skills add`, not the plugin. |
| **Workers Vitest plugin**: `@cloudflare/vitest-plugin` https://developers.cloudflare.com/workers/testing/vitest-integration/ | Tests run inside the Workers runtime locally (Miniflare). | MIT | None (local). | **USE WHEN** in the relay release. **Use `@cloudflare/vitest-plugin` 1.10.2.** `@cloudflare/vitest-pool-workers` is now deprecated on npm. |
| **Wrangler telemetry**: https://github.com/cloudflare/workers-sdk/blob/main/packages/wrangler/telemetry.md | Sends command, OS, IP, **whether an AI agent ran it and which one, and whether Cloudflare skills are installed**. Offers to update skills it installed. | — | **Yes, on by default.** | Opt out once (`npx wrangler telemetry disable` or `DO_NOT_TRACK=1`, which wins over everything); pin **≥ 4.128.0** (opt-out GitHub-lookup leak fixed); set `WRANGLER_NO_SKILLS_UPDATE_PROMPTS=true`. Latest 4.170.0. |

_Also checked:_ **Cloudflare MCP servers**: **SKIP** (unchanged; last push 2026-10-22). **Bookmarklets**: still nothing
bookmarklet-specific. Test fetcher parsing against saved private fixture pages, never live amazon.com.

## 7. Official Anthropic skills and plugins a solo developer might miss

Sources: `anthropics/skills` (19 skills; the Office skills moved to Apache-2.0 on 2026-11-06) and
`anthropics/claude-plugins-official` (43 plugin folders on 2026-12-01).

| Item | What it does | Data off the PC | Verdict |
|---|---|---|---|
| **claude-security** **NEW** (v0.13.1, 2026-11-25) | `/claude-security`: scan the codebase or **scan changes** (branch diff/PR), triage a SARIF list, suggest patches as patch files. Multi-agent, with each finding independently verified. Asks once to confirm the time and token cost. A full attack-surface run takes "one to two and a half hours". The `claude-security` shell command's sandbox is Linux-only; on Windows it runs only with `--no-sandbox`. | Code and diffs go to the model. **Reports usage counts through Claude Code telemetry** (off with `DISABLE_TELEMETRY=1`). | **USE WHEN** before releasing relay/crypto/Cloud Sync changes, as "scan changes" at `high`. Ron's call each time, since it is long and costly. |
| **security-guidance** (updated) | Layer 1 regex warnings; layer 2 an Opus review of every turn's diff (Stop hook); layer 3 an agentic review on `git commit`/push (max 20/hour). On Windows the commit reviewer runs through `claude.exe` (`SG_AGENTIC_CLI_PATH`). | **Each review sends changed paths, diff hunks and the diff's file contents; the commit review adds whatever it Reads/Greps.** Its README example costs ~$0.19 per diff review. **With a claude.ai sign-in, `DISABLE_TELEMETRY`/`NONESSENTIAL_TRAFFIC` silently disable its LLM reviews** (the patterns still run). | **USE WHEN** relay/crypto work is active (unchanged). Consider `ENABLE_STOP_REVIEW=0` to keep only the commit review. |
| **hookify**, **claude-md-management**, **pr-review-toolkit**, **code-review** plugin | hookify: markdown rules that warn or block. claude-md-management: audit CLAUDE.md. pr-review-toolkit: 6 review agents (comments, tests, silent failures, types…). code-review plugin: 4 agents with an 80-confidence filter, built for GitHub PRs. | None beyond the model. | **WATCH** (unchanged). For RW, the bundled `/code-review` (section 8) replaces the plugin; pr-review-toolkit's `silent-failure-hunter` is worth an occasional run. |

_Built-ins, no install:_ `/code-review` (see section 8), `/simplify` (now **cleanup only**, applies its fixes), `/security-review`
(see section 8 for the `origin` problem), **`/verify`** and **`/run`** (new: build, run and drive the app to confirm a
change; useful alongside RW's own screen tests), `/sitemap` (RW's own). **Skills over MCP** (beta) lets an MCP server
ship its own skills. Coverage of it is secondary only (UNVERIFIED), and it isn't needed for RW.

## 8. NEW: a fresh AI reviewer on each commit, alpha or release

**What leaves the PC is the same for every local option below.** The prompt, the diff, every file the reviewer reads
with its tools, and (without `--bare`) CLAUDE.md, auto memory and the git status snapshot all go to Anthropic over TLS.
Retention for a Pro/Max/Ultra sign-in is **30 days if "help improve Claude" is off, 5 years if on**. Check the setting
at claude.ai/settings/data-privacy-controls. Separately, Claude Code sends **metrics** (no code, prompts or paths;
`DISABLE_TELEMETRY=1`) and, for subscription sign-ins, **error reports** (redacted; `DISABLE_ERROR_REPORTING=1`). The
transcript also stays on disk in `~/.claude/projects/` for 30 days (`cleanupPeriodDays`). Source: Claude Code data-usage
docs.

**Cost yardstick** (API list prices, 2026-12-01): Opus 5.5 $4/$20 per MTok in/out; Sonnet 5.5 $2/$10; Haiku 5.5
$0.10/$0.50 (under 100k-token prompts). One review of ~30k tokens in and ~3k out costs about **$0.18 on Opus 5.5, $0.09
on Sonnet 5.5, under $0.01 on Haiku 5.5**. That matches security-guidance's logged $0.193. Multi-agent reviews
(`/code-review` at higher levels, `/simplify`) multiply it by roughly the agent count; per-level agent counts aren't
published (UNVERIFIED). On a subscription, local runs count against plan usage limits instead. Max, Ultra and Team plans
also include monthly API credits (pricing FAQ).

| Option | What it does | Maturity | Runs locally on Windows / from a hook or Python? | Cost | Data off the PC | Verdict |
|---|---|---|---|---|---|---|
| **Claude Code headless (`claude -p`)**: https://code.claude.com/docs/en/headless | Any prompt or skill non-interactively: `--output-format json` (includes `total_cost_usd`), `--json-schema` for structured findings, `--allowedTools`, `--max-budget-usd`, `--permission-prompts none`. Pipe the diff in (stdin cap 10 MB) so it needs no Bash access. | Claude Code **2.1.333** (2026-11-30); `stable` tag 2.1.330. | **Yes.** It's a plain subprocess call from Python. **Trade-off:** `--bare` (recommended for scripts; skips hooks, plugins, CLAUDE.md, memory) **does not use the subscription login and needs `ANTHROPIC_API_KEY`**. Without `--bare`, a `-p` run in the RW folder **runs RW's project hooks** (pre-build gate, discussion-mode, stamp) and loads CLAUDE.md. Test that the hooks don't block a read-only review. | Subscription usage (non-bare) or API tokens (bare). | Diff + files read (+ CLAUDE.md/memory if not bare). | **USE NOW as the chokepoint.** A `tools/ai_review.py` that runs `claude -p "/code-review medium <base>..HEAD" --output-format json --max-budget-usd <cap>` **at each alpha commit and at release** (post-commit or on demand, **not pre-commit**: reviews take minutes). Write the findings to a file Ron reads. |
| **Bundled `/code-review`**: https://code.claude.com/docs/en/code-review-local | Correctness-bug review of the branch, a revision range (`HEAD~15..HEAD`, `abc^..abc`), a branch or a path; levels `low` (fewest, most confident) to `max`; `--fix`, `--max-findings`. **Follows CLAUDE.md** (so RW's rules get checked); doesn't read REVIEW.md. | Bundled in Claude Code. | **Yes.** Under `-p` it runs in the foreground and returns the findings as text/JSON. A level passed in `-p` isn't remembered. | Normal session usage; higher levels cost more. | As above. | **USE NOW** as the reviewer the script above calls. `medium` per alpha, `high` at release. Never `max` without Ron asking (the skill's own rule). |
| **Ultrareview** (`/code-review ultra`, `claude ultrareview`): https://code.claude.com/docs/en/ultrareview | A multi-agent fleet in a **cloud sandbox**; every finding independently reproduced. 5–15 minutes. Branch diff up to 500 files / 8,000 lines. | Research preview. | `claude ultrareview [base]` blocks and prints the findings (`--json`, `--timeout`); `claude -p` does **not** wait. Needs a claude.ai sign-in. | **3 free runs per account (one-time), then ~$5–25 per review as usage credits.** | **Uploads a bundle of the repository** (branch mode; uncommitted `.env`-style files follow special rules) to Anthropic's cloud, or clones the PR from GitHub. | **USE WHEN** releasing a substantial relay/crypto/Cloud Sync change. Ron's call per run. Check first that `.private/` isn't in the bundle (it's a separate repo, but verify). |
| **`/security-review`** (built-in) | Security review of the branch diff against `origin/HEAD`. | Built-in. | Yes, but **it fails in RW**: it diffs against `origin/HEAD`, and RW has no `origin` remote (only `dev`/`prod`). Per the docs' error page, the fix is `git remote add origin …` + `set-head`, which clashes with RW's no-`origin` rule. The alternative is a project copy of the command, which is a `.claude/` change and so Ron's call. | Session usage. | As above. | **USE WHEN**, after Ron chooses a workaround. Until then, `claude-security`'s "scan changes" covers it. |
| **Claude Agent SDK (Python)**: https://code.claude.com/docs/en/agent-sdk/overview (PyPI `claude-agent-sdk`) | Claude Code's agent loop as a Python library (hooks, permissions, structured output). It runs the Claude Code binary. | **0.2.189 (2026-11-25)**; repo 8.7k stars; MIT package, but use is under Anthropic's Commercial Terms. | Yes (Python). The docs point SDK users to **API-key auth**; the claude.ai-login restriction is aimed at third-party products. | API tokens. | Same as the CLI. | **SKIP for now.** `claude -p` from Python does the same job with no new dependency and can use the subscription. Revisit if the review script needs tool-approval callbacks. |
| **claude-code-action** (GitHub Actions): https://github.com/anthropics/claude-code-action | Runs Claude Code on GitHub's runners on PR/push events; can run the `code-review` plugin with `--comment`. Auth by API key, a **subscription OAuth token** (`claude setup-token`), or OIDC federation. | **v1.0.291 (2026-11-30)**; 10.2k stars; very active. | Not local; GitHub-hosted runners. | Actions minutes (free on public repos) + tokens or subscription. | Runs where the code already is (GitHub). **The Claude GitHub App requests broad permissions** (Workflows, Repository hooks, Repository creation: write); a custom app can narrow them. | **SKIP**. RW reviews locally before anything is pushed, prod pushes deploy, and the app's permission set is wide. |

_Also checked:_ **Managed Code Review** (inline PR comments on Anthropic infrastructure): **Team/Enterprise plans only**.
**SKIP**. **`anthropics/claude-code-security-review`** Action: API key only, defaults to the retired
`claude-opus-4-1-20250805`, "not hardened against prompt injection", last push 2026-02-11. **SKIP**.

## 9. NEW: prose and terminology linting with a custom word list

**The RW-specific fact that decides this section:** Vale reads **comments only** in JS source (its docs say so). The
words people see in RW live in **string literals, template strings and JSX text**. RW's new `test/visible_text.{py,js}`
already extracts exactly that text with the build's Babel. So there are two clean routes: lint the JS strings through
ESLint (cspell plugin), or pipe the extractor's output into Vale via stdin. Both are local-only.

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **cspell** + **`@cspell/eslint-plugin`**: https://github.com/streetsidesoftware/cspell | Spell checker with **forbidden words**: `flagWords`, or `!word` in a word list. The ESLint plugin's `flagWords` take **a replacement suggestion: `word:suggestion` or `word->suggestion`**, and its options choose what to check: `checkStrings`, `checkStringTemplates`, `checkJSXText`, `checkComments`, `checkIdentifiers` (so a banned word used as a variable name needn't fire). The CLI checks whole files (HTML, Markdown, JS) with `includeRegExp` to narrow. | **10.6.0 (2026-11-28)** for both; 1.7k stars; very active (pushed today). Plugin peer: ESLint 8/9/10. | MIT | None documented (README); runs offline. | Node ≥22 (plugin ≥22.18). | **USE NOW for JS strings**, inside the ESLint chokepoint: `flagWords: ["old->new", …]` from GLOSSARY.md's retiring list, with `checkIdentifiers: false, checkComments: false`. Limit: entries are **single words**. Multi-word phrases need Vale or the ESLint rule below (phrase support is UNVERIFIED). |
| **Vale**: https://github.com/errata-ai/vale | Prose linter. **`substitution`** rules (`swap:` map with regex keys, capture groups, `ignorecase`/`matchcase`), **`existence`** rules, and **Vocabularies**: `reject.txt` (regex per line, flagged by `Vale.Avoid`), `accept.txt` (enforced casing via `Vale.Terms`). Markdown and HTML natively; code = comments only; tree-sitter **Views** can capture other syntax nodes (string-node capture is untested, UNVERIFIED); **stdin** with `--ext=.md`; `--output=JSON`. | Since 2017; **v3.29.0 (2026-11-26)**, weekly releases; 6.5k stars. | MIT | **None at lint time.** Vale's own docs: "Text leaves the machine: No". `vale sync` downloads packages/grammars only when configured. | One Go binary: `winget install -e --id errata-ai.Vale`, choco, scoop, or PyPI `vale` (downloads the same binary; PyPI is at 3.29.0.0, while npm `@vvago/vale` lags at 3.25.1). | **USE NOW for HTML/Markdown** (README, USER-GUIDE, the site pages, CHANGELOG) and **for `visible_text` output via stdin**. One `reject.txt`/substitution style generated from GLOSSARY.md is the single source. Python-friendly (PyPI pin). |
| **ESLint `no-restricted-syntax`** (built-in rule): https://eslint.org | AST selectors with regex on `Literal`/`TemplateElement`/`JSXText`, e.g. flag any string matching `/\bpassphrase\b/i` with a custom message. Handles phrases. | Part of ESLint 10.16. | MIT | None. | Nothing new once ESLint is in. | **USE WHEN** a retiring term is a **phrase** or needs a context-specific message. The config can be generated from the glossary to keep one source. |

_Also checked:_ **textlint** 16.1.4 (MIT, Node 22.12+): Markdown/text built in, HTML via a plugin last released
2024-08. No JS string-literal support was found. **SKIP**: Vale + cspell cover RW with less setup.
`textlint-rule-prh` (substitution dictionaries, 6.1.1) is good but needs textlint. **alex** 11.0.1: no release since
2023-08. **SKIP**. **codespell** 2.4.3 (PyPI, GPL-2.0): typo-only, no banned-word suggestions worth the extra tool.
**SKIP**.

---

## Sources

Registries and GitHub API (all read 2026-12-01):
- https://registry.npmjs.org/@playwright/cli, /@playwright/mcp, /chrome-devtools-mcp, /agent-browser, /remotion, /@remotion/cli, /axe-core, /@axe-core/playwright, /lighthouse, /@lhci/cli, /eslint, /eslint-plugin-react-hooks, /eslint-plugin-jsx-a11y, /@eslint/mcp, /@ast-grep/cli, /knip, /wrangler, /@cloudflare/vitest-pool-workers, /@cloudflare/vitest-plugin, /typescript, /typescript-language-server, /@anthropic-ai/claude-code, /@anthropic-ai/claude-agent-sdk, /alex, /textlint, /textlint-rule-prh, /textlint-plugin-html, /cspell, /@cspell/eslint-plugin, /@vvago/vale, /pa11y, /html-validate, /hyperframes
- https://pypi.org/pypi/playwright/json, /shot-scraper/json, /faster-whisper/json, /claude-agent-sdk/json, /vale/json, /anthropic/json, /codespell/json, /proselint/json
- https://api.github.com/repos/ (microsoft/playwright-cli, microsoft/playwright-mcp, microsoft/playwright, ChromeDevTools/chrome-devtools-mcp, vercel-labs/agent-browser, anthropics/skills, anthropics/claude-plugins-official, remotion-dev/remotion, digitalsamba/claude-code-video-toolkit, Leonxlnx/earshot, ggml-org/whisper.cpp, dequelabs/axe-core, simonw/shot-scraper, ast-grep/ast-grep, ast-grep/ast-grep-mcp, webpro-nl/knip, cloudflare/skills, cloudflare/mcp-server-cloudflare, anthropics/claude-code-action, anthropics/claude-code-security-review, anthropics/claude-agent-sdk-python, errata-ai/vale, get-alex/alex, textlint/textlint, streetsidesoftware/cspell, pa11y/pa11y, eslint/eslint, FFmpeg/FFmpeg, GoogleChrome/lighthouse, heygen-com/hyperframes), plus their `/releases` for earshot, whisper.cpp, ast-grep, vale, claude-code-action, chrome-devtools-mcp, agent-browser, playwright, playwright-cli, claude-code-video-toolkit
- https://api.github.com/repos/anthropics/claude-plugins-official/contents/plugins and /commits; https://api.github.com/repos/anthropics/skills/contents/skills and /commits

Docs, READMEs and release notes:
- https://code.claude.com/docs/en/headless
- https://code.claude.com/docs/en/code-review
- https://code.claude.com/docs/en/code-review-local
- https://code.claude.com/docs/en/ultrareview
- https://code.claude.com/docs/en/github-actions
- https://code.claude.com/docs/en/commands
- https://code.claude.com/docs/en/errors.md (section "/security-review fails without origin/HEAD")
- https://code.claude.com/docs/en/data-usage
- https://code.claude.com/docs/en/agent-sdk/overview
- https://platform.claude.com/docs/en/about-claude/pricing
- https://github.com/anthropics/claude-code-security-review
- https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/{claude-security,code-review,pr-review-toolkit,security-guidance,receipts,project-artifact,typescript-lsp}/README.md
- https://raw.githubusercontent.com/microsoft/playwright-cli/main/README.md
- https://raw.githubusercontent.com/ChromeDevTools/chrome-devtools-mcp/main/README.md
- https://raw.githubusercontent.com/vercel-labs/agent-browser/main/README.md
- https://raw.githubusercontent.com/Leonxlnx/earshot/main/README.md
- https://raw.githubusercontent.com/remotion-dev/remotion/main/LICENSE.md
- https://www.remotion.dev/docs/telemetry
- https://raw.githubusercontent.com/cloudflare/skills/main/README.md
- https://raw.githubusercontent.com/cloudflare/workers-sdk/main/packages/wrangler/telemetry.md
- https://raw.githubusercontent.com/cloudflare/workers-sdk/main/packages/wrangler/CHANGELOG.md
- https://raw.githubusercontent.com/typescript-language-server/typescript-language-server/master/CHANGELOG.md
- https://raw.githubusercontent.com/heygen-com/hyperframes/main/README.md
- https://ffmpeg.org/download.html
- https://docs.vale.sh/formats/code
- https://docs.vale.sh/topics/views
- https://docs.vale.sh/topics/installation
- https://docs.vale.sh/checks/substitution.md
- https://docs.vale.sh/keys/vocabularies.md
- https://docs.vale.sh/topics/cli.md
- https://docs.vale.sh/guides/ai-review.md
- https://cspell.org/docs/forbidden-words
- https://cspell.org/docs/dictionaries/custom-dictionaries
- https://cspell.org/docs/getting-started
- https://raw.githubusercontent.com/streetsidesoftware/cspell/main/packages/cspell/README.md
- https://raw.githubusercontent.com/streetsidesoftware/cspell/main/packages/cspell-eslint-plugin/README.md
- https://github.com/textlint/textlint

Secondary (search results, used only where marked UNVERIFIED):
- https://dataconomy.com/2026/11/26/anthropic-adds-skills-over-mcp-to-claude-and-claude-code/
- https://aiparabellum.com/whats-new-in-claude-code-nov-23-29/
- https://github.com/heygen-com/hyperframes/pull/4500
- https://github.com/heygen-com/hyperframes/pull/5490
- https://hyperframes.heygen.com/packages/cli
- https://github.com/bowenlabs/louise-toolkit/pull/514 (the "extract strings, then lint with Vale" pattern)
