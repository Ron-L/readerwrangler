Surveyed: 2026-12-29
Next due: 2027-01-26

# Tools for Claude worth using in ReaderWrangler — survey

_Skills, plugins, tool servers and agent-driven CLI tools appear faster than Claude's training data keeps up with, so
this survey is re-run every 4 weeks (Ron, 2026-11-03). The two lines above are the reminder's only state: the
`survey-check.py` hook (local tooling) raises a refresh once "Next due" is reached; `/tool-survey` re-runs it; "not now"
moves "Next due". Installing anything is Ron's call — read it and pin an exact version first._

**Third run, 2026-12-29** — **Claude checked against primary sources (2026-12-29):** the versions and licences of Pillow 13.0.0 (MIT-CMU), Playwright Python 1.66.1, ColorAide 8.20, @playwright/cli 0.1.27, axe-core and @axe-core/playwright 4.14.1 (MPL-2.0), ESLint 10.17.0, TypeScript 7.1.2 (npm `latest`), chrome-devtools-mcp 1.17.0 (now BSD-3-Clause), SVGO 4.1.0, @cloudflare/vitest-plugin 1.13.2 (npm/PyPI registries); Vale v3.33.2 (GitHub release 2026-12-26) against PyPI's 3.31.0.0; resvg v0.51.0 (2026-12-07). Entries still marked UNVERIFIED below were not confirmed. Written by the research agent, from the npm/PyPI registries, the GitHub API (repo stats and
release notes), each tool's own README/docs, the W3C manifest spec, the Chrome DevTools Protocol definition and Claude
Code's own CHANGELOG and docs. Two new sections this run: **10, logo and icon production** and **11, colour-blindness
simulation and contrast**. Nothing was installed. **Not confirmed from a primary source (UNVERIFIED):** whether
`tsc --lsp --stdio` exists in TypeScript 7.1 (secondary sources only); favseed's CLI behaviour; a11y-ja-mcp's claims;
the realfavicon CLI's network use; agent-browser's telemetry (its README is silent).

---

## Changed since 2026-12-01

**New tools and capabilities worth listing**
1. **Colour-blindness simulation needs no new tool.** Chrome's DevTools Protocol command
   `Emulation.setEmulatedVisionDeficiency` (types `achromatopsia`, `deuteranopia`, `protanopia`, `tritanopia`,
   `blurredVision`, `reducedContrast`; no longer marked experimental) works from **Python Playwright** through
   `context.new_cdp_session(page)`, and it shows in screenshots (Puppeteer's own docs screenshot after each call). RW's
   venv already has Playwright. **USE NOW** for section 11.
2. **ColorAide 8.20 (Python, MIT, pure Python, 2026-12-28)** simulates protan/deutan/tritan (Brettel, Viénot,
   Machado, with severity) and computes WCAG 2.1 contrast and colour distance. It lets a test *compute* whether two
   theme colours stay apart under each deficiency, rather than eyeballing screenshots. **USE WHEN** section 11's test is
   built.
3. **Icon set: a small Python pipeline beats every generator found.** Render the SVG with Playwright (already in the
   venv) or the **resvg 0.51 CLI** (1.8 MB Windows zip), write the `.ico` with **Pillow 13.0**, and check the maskable
   safe zone with a ~20-line Pillow script (the W3C spec: a centred circle of radius 40% of the icon). No CLI checker
   for the safe zone exists (searched). RW's `manifest.json` still says `"purpose": "any maskable"` on both icons, which
   the generators below and web.dev advise against.
4. **`@vite-pwa/assets-generator` 2.0.0** is the one generator that makes *separate* "any" (5% padding, transparent)
   and "maskable" (30% padding, solid background) files from one SVG, locally with sharp. **WATCH / fallback** (169
   stars, Node). `pwa-asset-generator` 8.1.7 declares the *same* file twice (`any` and `maskable`), so it doesn't fit.
5. **Platform:** **Skills from MCP servers went GA** in Claude Code 2.1.353 (changelog). This was UNVERIFIED beta last
   run. **Opus 5.6 and Sonnet 5.6** are the new defaults (2.1.354) at the same $4/$20 and $2/$10 per MTok. The cost
   yardstick in section 8 stands.

**New versions (material ones)**
- **Playwright CLI 0.1.25 → 0.1.27** (2026-12-17). 0.1.26 **records MP4 (AV1) with Chromium's built-in encoder, no
  FFmpeg**; `requests` shows CORS failure reasons. 0.1.26 also adds `list --all` (shows your Chrome/Edge profiles) and
  `attach --cdp="extension://chrome/Profile 1"`, which is **more ways to reach the signed-in browser. Never use them.**
- **Playwright Python 1.65.2 → 1.66.1** (2026-12-18): `screencast.start(path="x.mp4")` records AV1 MP4 without FFmpeg
  (Chromium only). `connect_over_cdp("extension://chrome")` reaches a real profile; the same warning applies. **RW's
  venv is at 1.64.1** (checked in `.venv`), not 1.65.2 as the last report implied.
- **Chrome DevTools MCP 1.14.0 → 1.17.0** (2026-12-17). **Its license changed from Apache-2.0 to BSD-3-Clause in
  1.17.0** (npm metadata per version), and the GitHub repo is now a read-only mirror of Chromium's `devtools-frontend`.
  1.16 turned "DevTools comments" tools on by default; 1.17 adds window recording in `screencast_start`. The telemetry
  opt-outs are unchanged. Its `emulate` tool has **no** vision-deficiency option (tool reference).
- **TypeScript npm `latest` is now 7.1.2** (2026-12-17). It ships new API entry points (`typescript/sync`, `/async`…)
  but still **no `tsserver.js`**. A third-party issue reports that typescript-language-server 6.1.0 refuses it, which
  confirms last run's inference. **Keep `typescript@6.0.3` pinned** (still the newest 6.x).
- **Vale 3.29 → 3.33.2** (GitHub, 2026-12-26). 3.33.1 fixes "since v3.30.0, a rule could occasionally miss a match" and
  adds `--no-skip`. 3.33.2 fixes a security advisory in `vale sync` (untrusted configs only). **PyPI `vale` lags at
  3.31.0.0**, inside the missed-match window. Pin the GitHub/winget binary ≥ 3.33.2, or wait for PyPI.
- **security-guidance 2.0.27** (2026-12-15). On commit it now runs a **local scan for live keys** (no model, includes
  `.env`). On first use it **pip-installs the Agent SDK into the plugin's data folder** (the old copy was ~450 MB). Its
  README cost line is unchanged (~$0.19 per diff review).
- Lighthouse 13.6.0 → **13.9.1** (2026-12-18). ESLint 10.16 → **10.17.0**. cspell + plugin 10.6 → **10.7.0**. ast-grep
  → **0.51.4**. knip → 6.59.0. Remotion → **4.0.552** (license text unchanged). Wrangler → **4.177.0**.
  `@cloudflare/vitest-plugin` 1.10.2 → **1.13.2**. agent-browser → 0.45.1. HyperFrames 0.10.4 → **0.10.81** (116k
  stars). Claude Code → **2.1.358** (`stable` 2.1.352). Claude Agent SDK (PyPI) → 0.2.205. html-validate → 11.30.0.
  FFmpeg 9.0.3 and 9.1 unchanged. Earshot v1.0.0 and whisper.cpp v1.9.6 unchanged.

**Verdicts or notes that moved**
- **`/code-review`**: below `max` on Opus 5.5+ it now **hides nits and pre-existing bugs by default**, also under
  `claude -p` from v2.1.347; `--include-nits` / `--include-pre-existing` bring them back. It **now reads `REVIEW.md`**,
  but per the docs "the root `REVIEW.md` from your **`origin`** remote's default branch". **RW has no `origin`, so a
  `REVIEW.md` would very likely be ignored in RW.** That is inferred from the docs' wording; test before relying on it.
  The review script stays **USE NOW**.
- **Deque Axe MCP Server** now has a **free plan** (Deque blog, 2026-11-16). It is still proprietary, needs a Deque
  account and API key, and runs in Docker. **SKIP** (unchanged, reason updated).
- **html-validate**: its README now says "Offline HTML5 validator" and it has no network dependencies. Still **WATCH**,
  but its data question is answered.
- **Wrangler telemetry** now also lists "counts of local resources (Workers, KV namespaces, D1…)" and the browser user
  agent. It is not clear whether this is new or was missed last run. The opt-out advice stands.
- **Playwright Python** moves from "USE WHEN reel" to **USE NOW** as well, because sections 10 and 11 use it today
  (icon rendering, CVD screenshots).

**Gone, renamed or deprecated**
- `digitalsamba/claude-code-video-toolkit` was **renamed** `agent-video-toolkit` (v0.33.0, 2026-12-25); still WATCH.
- Chrome DevTools MCP's development moved off GitHub (see above). The tool itself isn't gone.
- Nothing listed last run disappeared.

---

## Summary: top recommendations (updated)

1. **Browser driver: Playwright CLI 0.1.27 + its skills.** **USE NOW**. Never `attach --extension`, `attach --cdp=
   extension://…` or `list --all` against the real browser.
2. **Icons (now): Playwright Python (already installed) + Pillow 13.0.0** for a `tools/` script that renders every size
   from the SVG, writes `favicon.ico`, makes a separate padded maskable PNG, and **fails when anything lies outside the
   40% safe circle**. **USE NOW** (Pillow is one new pinned dependency, Ron's call).
3. **Colour-blindness + contrast (now): CDP `Emulation.setEmulatedVisionDeficiency` via Python Playwright** for
   screenshots of each theme, and **axe-core 4.14.1's contrast rules** for the numbers. Add **ColorAide 8.20** when the
   test should compute whether theme colours stay distinguishable. **USE NOW / USE WHEN**.
4. **Accessibility: axe-core 4.14.1** via Python Playwright, plus scripted keyboard walks. **USE NOW** (unchanged).
5. **Code quality: ESLint 10.17 + react-hooks 7.1.1**, plus **typescript-lsp with `typescript@6.0.3` pinned**. **USE
   NOW**. Do not let npm resolve TypeScript 7.x.
6. **A fresh AI reviewer per alpha/release:** `claude -p "/code-review medium <base>..HEAD" --output-format json`.
   **USE NOW**. Pass `--include-nits` only at release if wanted. Don't count on `REVIEW.md` in RW (no `origin`).
7. **Retiring words:** `@cspell/eslint-plugin` 10.7.0 on JS strings; **Vale ≥ 3.33.2** (binary, not PyPI 3.31) on
   HTML/Markdown and on `visible_text` output. **USE NOW** (unchanged, version note new).
8. **Video: Remotion 4.0.552 or FFmpeg 9.0.3, + Earshot 1.0.** **USE WHEN** making the reel. Playwright can now record
   MP4 directly. AV1 needs re-encoding to H.264 with FFmpeg for wide playback (well-known codec support, not re-checked).
9. **The caution for every agent tool still holds.** Whatever the agent sees goes to the model. Use the demo library
   only, never the real library or an amazon.com tab.

---

## 1. Browser automation and testing an agent can drive

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **Playwright CLI + skills**: https://github.com/microsoft/playwright-cli (npm `@playwright/cli`) | Shell commands for click/drag/keys, `snapshot`, `screenshot`, tracing, `video-start --cursor --fps`, chapters. **0.1.26: `video-start demo.mp4` records AV1 MP4 with Chromium's own encoder (no FFmpeg)**; snapshot diffs inline; network mocks. **0.1.27: CORS failure reasons in `requests`**; WebKit Tab-to-links option. | First npm 2026-01-26; **0.1.27 (2026-12-17)**; 16.3k stars, pushed 2026-12-29; still 0.x. | Apache-2.0 | No telemetry in README. Snapshots and screenshots go to the model. **0.1.26 widened the routes into your signed-in browser** (`list --all` shows profiles, `attach --cdp=extension://chrome/<Profile>`). | Node + global npm; Chrome/Edge or bundled browsers. FFmpeg no longer needed for MP4. | **USE NOW**. Pin `0.1.27`. **Never** `attach --extension`, `attach --cdp=extension://…` / `remote-debugging://…`, or `list --all`. |
| **Playwright library (Python)**: https://playwright.dev/python/ (PyPI `playwright`) | Full scripting library. `page.screencast` takes; **1.66: `.mp4` path records AV1 MP4 in Chromium**. `context.new_cdp_session(page)` reaches raw CDP (section 11). `page.screenshot(omit_background=True)` renders SVG to transparent PNG (section 10). `emulate_media(color_scheme, forced_colors, contrast)`. | **1.66.1 (2026-12-18)**, Chromium 161. **RW's `.venv` has 1.64.1.** | Apache-2.0 | None documented. 1.66's `connect_over_cdp("extension://chrome")` can reach a real profile: never use it. | Already installed. | **USE NOW** for sections 10–11. Bump the pin deliberately when the reel needs MP4. |
| **Chrome DevTools MCP**: https://github.com/ChromeDevTools/chrome-devtools-mcp | Agent bridge to Chrome: input, console, network (with service workers), mocks, logpoints, performance traces, `lighthouse_audit`, screencast (1.17: whole window), element-scoped accessibility snapshots (1.16), DevTools comments (on by default since 1.16). `emulate` covers colour scheme, forced colours, `prefers-contrast`, reduced motion, **not vision deficiency**. | **1.17.0 (2026-12-17)**; 64.9k stars; weekly releases. GitHub is now a **read-only mirror**; source in Chromium `devtools-frontend`. | **BSD-3-Clause from 1.17.0** (Apache-2.0 up to 1.16.0) | **Yes, by default:** Google usage statistics (`--no-usage-statistics` / `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS` / `CI`); CrUX lookups send trace URLs (`--no-performance-crux`); update check (`CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS`). | Node + Chrome. | **USE WHEN** chasing load time or a Lighthouse pass, always with the three opt-outs (unchanged). |
| **agent-browser** (Vercel Labs): https://github.com/vercel-labs/agent-browser | A Rust CLI over CDP (plus Firefox via BiDi), refs, screenshots, `record`. | **0.45.1 (2026-12-15)**; 57k stars in 11.5 months. | Apache-2.0 | README says nothing about telemetry (UNVERIFIED either way). | npm + Chrome for Testing. | **WATCH**. It overlaps Playwright CLI (unchanged). |

_Also checked:_ **Playwright MCP** 0.0.88 (2026-12-17): **SKIP** while the CLI exists. **Claude in Chrome**: **SKIP for
RW** (real signed-in profile). Claude Code 2.1.3xx now lets auto mode act in it without asking in VS Code, which is one
more reason to stay off it. **Anthropic `webapp-testing` skill**: **SKIP**; its `with_server.py` pattern is worth copying.

## 2. Video assembly and sound (20–30 s sizzle reel)

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **Remotion** + agent skills: https://www.remotion.dev/docs/ai/skills | React components rendered to MP4, with official skills. | **4.0.552 (2026-12-28)**; 82k stars. LICENSE still "In Remotion 5.0, the license will slightly change" (no date). | Remotion License: free for individuals and ≤3-employee companies. | Telemetry page: renders report through `@remotion/licensing` "sometimes"; per the last run, CLI renders report only with a license key set (not re-confirmed word for word this run). | Node project + headless Chrome download. | **USE WHEN** the reel needs animated titles or zooms. CLI render, no key (unchanged). |
| **FFmpeg**: https://ffmpeg.org/download.html (Windows builds: gyan.dev) | Trim, concat, crossfades, **AV1 MP4 from Playwright → H.264** for upload, music ducking, captions. | **9.1 "Gauss" (2026-11-20)**; **9.0.3 "Lei" (2026-11-28)**; no newer (download page, 2026-12-29). | LGPL/GPL | None. | Folder of exes; Ron's PATH has 9.0.2 (last run). | **USE WHEN** assembling (unchanged). |
| **Earshot**: https://github.com/Leonxlnx/earshot | Sound for coding agents: `earshot make "<words>"` renders sounds on CPU with no model and no network; ranks and checks sound against cuts. | **v1.0.0 (2026-11-20)**, no newer release; 8.1k stars; pushed 2026-12-19. Git install, not PyPI. | MIT code; rendered output "free for any use"; sources CC0/public-domain, credited. | `make`/`sfx`/`kit`: none. `listen` downloads ~1.1 GB of models once; the `llm` route uploads audio to Gemini only with your key + `--yes-upload`. | git + venv + CPU torch; 2.2 GB with the listening models. | **USE WHEN** syncing sound to cuts (unchanged). Pin the `v1.0.0` tag; never set a Gemini key. |
| **HyperFrames** (HeyGen): https://github.com/heygen-com/hyperframes | HTML → deterministic MP4 by CLI, with Claude skills. | **0.10.81 (2026-12-29)**, about 77 releases in four weeks; **116k stars in 9 months** (hype signal). | Apache-2.0 | **Its privacy page:** usage data is on after a first-run notice **outside the EU/EEA/UK/CH** (sent to PostHog US cloud: commands, render performance, OS, the coding agent's name; "never sent: file paths, project names, composition content, prompts, video"). Off until consent in the EU. Opt-out: `npx hyperframes telemetry disable` / `HYPERFRAMES_NO_TELEMETRY=1` / `DO_NOT_TRACK=1`. | Node 22.19+ + FFmpeg. | **WATCH**. It overlaps Remotion, and telemetry is on by default for Ron (unchanged). |
| **whisper.cpp**: https://github.com/ggml-org/whisper.cpp | Local speech-to-text with word timestamps. | **v1.9.6 (2026-11-23)**, unchanged; 56.6k stars. | MIT | None after model download. | MSVC build or Remotion's installer. | **USE WHEN** a voice-over needs captions; likely not needed. |
| **Music and SFX sources**: Pixabay / Freesound | Prefer Freesound CC0 (or CC-BY with credits); avoid CC-BY-NC; record URL + license per track. Earshot covers most UI/foley SFX. | — | Per item | Download only. | — | **USE WHEN** (unchanged; licences not re-read this run). |

_Also checked:_ **agent-video-toolkit** (renamed from claude-code-video-toolkit, v0.33.0 2026-12-25, MIT): still
cloud-first, **WATCH / borrow ideas**. **faster-whisper** 1.2.1 (2025-10-31, no release since): **SKIP**.

## 3. Accessibility checking an agent can run

| Tool | What it does | Maturity | License | Data off the PC | Footprint | Verdict |
|---|---|---|---|---|---|---|
| **axe-core** + **`@axe-core/playwright`**: https://github.com/dequelabs/axe-core | In-page rules engine (contrast, names, ARIA, landmarks); also the contrast half of section 11. | **4.14.1** (axe-core 2026-11-16; `@axe-core/playwright` 2026-11-24), unchanged; 8.1k stars, pushed 2026-12-24. | MPL-2.0 | None documented. | Inject `axe.min.js` from Python Playwright. | **USE NOW** (unchanged): run it over each main screen and dialog of the demo library, **in all four themes**. |
| **Keyboard-focus checks** (scripted Playwright) | Tab/Shift+Tab walks with focus screenshots; focus-order and Esc assertions. | — | — | None. | — | **USE NOW** (unchanged). |
| **Lighthouse**: https://github.com/GoogleChrome/lighthouse | Accessibility/performance/best-practice scores (axe underneath). **The PWA category was removed in v12**, so it no longer audits maskable icons. | **13.9.1 (2026-12-18)**; 31.5k stars. | Apache-2.0 | Opt-in error reporting (baseline; not re-read). | npm, or via DevTools MCP. | **USE WHEN** doing performance or a pre-launch audit (unchanged). |

_Also checked:_ **Deque Axe MCP Server** (https://github.com/dequelabs/axe-mcp-server-public): a **free plan since
2026-11-16**, but proprietary, needs a Deque API key, and runs in Docker. **SKIP**. **a11y-ja-mcp** 0.3.2 (npm, MIT,
created 2026-11-25): axe plus real keyboard checks of modals. Its "caught bugs Lighthouse missed" claim is the author's
own (UNVERIFIED). **WATCH** as ideas for RW's own focus walks. **axe-playwright-python** 0.1.10 (2026-11-30): a thin
wrapper with a bundled axe copy, **SKIP** (RW injects a pinned `axe.min.js` itself). **html-validate** 11.30.0 (MIT,
README: "Offline HTML5 validator"): **WATCH** for the static site pages. **`eslint-plugin-jsx-a11y`** 6.10.2 (ESLint ≤9):
**SKIP**. **pa11y** 10.0.0: **SKIP**.

## 4. Screenshots and user-guide generation

| Tool | What it does | Verdict |
|---|---|---|
| **Playwright** (Python shot-list script, or CLI `screenshot`) + injected overlay | Element/full-page shots at 2×, annotated, regenerated from the demo library each release. The same script can make the **1200×630 social-sharing image** from an HTML card (section 10) and the **CVD variants** (section 11). | **USE WHEN** writing the user guide (unchanged). One shot-list script is the anti-staleness mechanism. |

_Also checked:_ **shot-scraper** 1.12 (2026-09-14): **SKIP** (thin layer over Playwright, unchanged).

## 5. Code quality on a 20k-line single JS file

| Tool | What it does | Maturity | License | Data off the PC | Verdict |
|---|---|---|---|---|---|
| **ESLint** (`no-use-before-define`, `no-undef`, `no-unused-vars`) + **`eslint-plugin-react-hooks`**: https://eslint.org | Same-scope TDZ reads, undefined names, dead locals, rules-of-hooks, exhaustive-deps. | ESLint **10.17.0 (2026-12-11)**; react-hooks **7.1.1** (2026-04-17), unchanged. | MIT | None. | **USE NOW** as a commit-hook ratchet (unchanged). |
| **typescript-lsp plugin** (official, v1.0.0): https://github.com/anthropics/claude-plugins-official/tree/main/plugins/typescript-lsp | Go-to-definition, references, diagnostics for `.js/.jsx` via `typescript-language-server --stdio`. | Plugin unchanged; typescript-language-server **6.1.0** (2026-11-12), unchanged. | Apache-2.0 | None. | **USE NOW, pinned:** `typescript-language-server@6.1.0` + **`typescript@6.0.3`**. npm `latest` is **7.1.2**, which has no `tsserver.js` (package metadata: `main` absent, new `typescript/sync` etc. entry points). A third-party bug report says the 6.1.0 server refuses it. TS 7's own native LSP (`tsc --lsp`) is UNVERIFIED and isn't what the plugin calls. |
| **ast-grep**: https://github.com/ast-grep/ast-grep | Structural search/rewrite by syntax pattern. | **0.51.4 (2026-12-12)**; 17.3k stars. | MIT | None. | **USE WHEN** lifting pieces out of the giant component or running class-of-sites combs (unchanged). CLI, not MCP. |

_Also checked:_ **ESLint MCP**: **SKIP**. **code-modernization** plugin: **WATCH**. **knip** 6.59.0: **SKIP** until there's
a module graph. **eslint-plugin-unused-imports** 4.4.1: **SKIP** (no imports to speak of in RW).

## 6. Cloudflare Workers, bookmarklets and extensions

| Tool | What it does | License | Data off the PC | Verdict |
|---|---|---|---|---|
| **Cloudflare Skills**: https://github.com/cloudflare/skills | Agent skills (wrangler, workers-best-practices, durable-objects…). The plugin route (`/plugin install cloudflare@cloudflare`, also listed in Anthropic's marketplace) **still bundles Cloudflare's remote MCP server**. 3.8k stars, pushed 2026-12-17. | Apache-2.0 | Skills are local text; the MCP talks to your account. | **USE WHEN** doing the relay worker release (unchanged): copy the skill folders or `npx skills add`, not the plugin. |
| **Workers Vitest plugin**: `@cloudflare/vitest-plugin` https://developers.cloudflare.com/workers/testing/vitest-integration/ | Tests inside the Workers runtime locally (Miniflare). | MIT | None (local). | **USE WHEN** in the relay release, **1.13.2** (2026-12-21). |
| **Wrangler telemetry**: https://github.com/cloudflare/workers-sdk/blob/main/packages/wrangler/telemetry.md | Sends command, OS, browser user agent, **whether an AI agent ran it and which one, whether Cloudflare skills are installed, and counts of local resources** (Workers, KV, D1, R2… "no actual data values, keys… or resource IDs"). | — | **Yes, on by default.** | Opt out once (`npx wrangler telemetry disable`, or `DO_NOT_TRACK=1`, which "takes precedence over all other telemetry settings"); pin ≥ 4.128.0; `WRANGLER_NO_SKILLS_UPDATE_PROMPTS=true`. Latest **4.177.0** (2026-12-22). |

_Also checked:_ **Cloudflare MCP servers**: **SKIP** (unchanged). **Bookmarklets**: still nothing bookmarklet-specific.
Test fetcher parsing against saved private fixture pages, never live amazon.com.

## 7. Official Anthropic skills and plugins a solo developer might miss

Sources: `anthropics/skills` (19 skills; December commits only updated `claude-api`), and
`anthropics/claude-plugins-official` (43 Anthropic plugin folders, 14 external; the marketplace file lists **316**
plugins in all, 2026-12-29).

| Item | What it does | Data off the PC | Verdict |
|---|---|---|---|
| **claude-security** (v0.13.1, unchanged) | `/claude-security` scan of the codebase or **scan changes**; multi-agent, each finding verified; patch files. Long and costly (a full run takes "one to two and a half hours"). Its CLI sandbox is Linux-only, so on Windows it runs only with `--no-sandbox`. | Code and diffs go to the model; usage counts go through Claude Code telemetry. | **USE WHEN** before releasing relay/crypto/Cloud Sync changes, "scan changes" at `high`. Ron's call each time (unchanged). |
| **security-guidance** (**2.0.27**, 2026-12-15) | Regex warnings on edits; an Opus review of each turn's diff (Stop hook); an agentic review on commit/push. **New: a local live-key scan of each commit** (about 20 providers, private keys, `.env` included; no model). **New: it pip-installs the Agent SDK into `~/.claude/plugins/data/security-guidance-claude-plugins-official/`** on first use. On Windows the commit reviewer uses the SDK's bundled Claude Code or `~\.local\bin\claude.exe`. | Each review sends paths, diff hunks and the diff's file contents (commit reviews also send what they read). ~$0.19 per diff review (README log line). **With a claude.ai sign-in, `DISABLE_TELEMETRY` / `DO_NOT_TRACK` / `NONESSENTIAL_TRAFFIC` still silently stop the LLM reviews** (the key scan and patterns keep running). | **USE WHEN** relay/crypto work is active (unchanged). `ENABLE_STOP_REVIEW=0` keeps only the commit review. Budget the extra disk for the SDK install. |
| **hookify**, **claude-md-management**, **pr-review-toolkit**, **code-review** plugin | As last run. | None beyond the model. | **WATCH** (unchanged). The bundled `/code-review` replaces the plugin for RW. |
| **superpowers** (obra, in Anthropic's marketplace): https://github.com/obra/superpowers | A methodology plugin: brainstorming, subagent-driven development, built-in code review. v7.1.0 (2026-12-12), MIT, **345k stars** (hype signal). | Model only (not read in detail). | **SKIP**. It replaces the very process RW's CLAUDE.md, hooks and sprints define, and running two process frameworks would conflict. |

_Built-ins, no install:_ `/code-review` (section 8), `/simplify` (cleanup only), `/security-review` (still needs
`origin/HEAD`; the errors page is unchanged), `/verify`, `/run` and the new **`/run-skill-generator`**, and **`/eval-builder`**
(beta: replays `/code-review` on past PRs to test a `REVIEW.md`; needs PRs, so not RW). **Skills from MCP servers: GA
in 2.1.353.** **Claude Platform** (a built-in plugin that searches the Claude API docs) is not needed for RW.

## 8. A fresh AI reviewer on each commit, alpha or release

**What leaves the PC is the same for every local option** (unchanged from last run): the prompt, the diff, every file
the reviewer reads, and (without `--bare`) CLAUDE.md, memory and git status go to Anthropic. Retention for a
subscription sign-in is 30 days with "help improve Claude" off, 5 years with it on. Metrics and error reports have their
own switches (`DISABLE_TELEMETRY=1`, `DISABLE_ERROR_REPORTING=1`).

**Cost yardstick** (Claude Code changelog 2.1.354, 2026-12): the new defaults **Opus 5.6 $4/$20 and Sonnet 5.6 $2/$10
per MTok**, the same as 5.5. One ~30k-in/3k-out review costs **≈ $0.18 on Opus, $0.09 on Sonnet**. On a subscription it
counts against plan usage instead. Effort now **starts at medium** on the 5.6 models, so a saved effort doesn't carry
over.

| Option | What it does | Maturity | Runs locally on Windows / from Python? | Cost | Data off the PC | Verdict |
|---|---|---|---|---|---|---|
| **Claude Code headless (`claude -p`)**: https://code.claude.com/docs/en/headless | Any prompt/skill non-interactively; `--output-format json` (now with `earlier_results`), `--json-schema`, `--max-budget-usd`. | **2.1.358** (2026-12-24); `stable` 2.1.352. | **Yes.** `--bare` still **needs `ANTHROPIC_API_KEY`** and skips hooks/CLAUDE.md; docs: it "will become the default for `-p` in a future release", so **pass the mode explicitly** in the script. Without `--bare`, project hooks run. | Subscription (non-bare) or API (bare). | Diff + files read (+ CLAUDE.md/memory if not bare). | **USE NOW as the chokepoint** (unchanged): `tools/ai_review.py` → `claude -p "/code-review medium <base>..HEAD" --output-format json --max-budget-usd <cap>` at each alpha and release. |
| **Bundled `/code-review`**: https://code.claude.com/docs/en/code-review-local | Correctness review of a range/branch/path; `low`…`max`; `--fix`, `--max-findings`, **`--stack`** (new), **`--include-nits`, `--include-pre-existing`** (new; hidden by default below `max` on Opus 5.5+, also in `-p` from 2.1.347). Findings labelled `security` / `review-md`. **Reads `REVIEW.md` "from your `origin` remote's default branch"**, which RW lacks. | Bundled. | **Yes**; under `-p` it waits for a local review. | Session usage. | As above. | **USE NOW**: `medium` per alpha, `high` (optionally `--include-nits`) at release. Never `max` unasked. Test whether a `REVIEW.md` is read before writing one (likely not, since there's no `origin`). |
| **Ultrareview** (`/code-review ultra`): https://code.claude.com/docs/en/ultrareview | Multi-agent cloud review, each finding reproduced. | Research preview. | `claude ultrareview` blocks and prints; needs a claude.ai sign-in. Folder-trust prompt now defaults to No. | **3 free runs per account (one-time), then "typically $5 to $25"** in usage credits (docs, confirmed this run). | **Uploads a bundle of the repository** (branch mode). | **USE WHEN** releasing a big relay/crypto/Cloud Sync change. Ron's call per run (unchanged). |
| **`/security-review`** | Branch-diff security review against `origin/HEAD`. | Built-in. | **Still fails in RW** (no `origin`; errors page unchanged). | — | — | **USE WHEN** Ron picks a workaround (unchanged). |
| **Claude Agent SDK (Python)** | Agent loop as a library. | **0.2.205** (2026-12-24). | Yes; API-key auth. | API tokens. | As CLI. | **SKIP for now** (unchanged). |
| **claude-code-action** | Claude Code on GitHub runners. | v1.0.x; 11.3k stars. | Not local. | — | Broad GitHub App permissions. | **SKIP** (unchanged). |

## 9. Prose and terminology linting with a custom word list

(RW's decision of 2026-12-01 stands: keep RW's own anti-glossary test. These are complements.)

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **cspell** + **`@cspell/eslint-plugin`**: https://github.com/streetsidesoftware/cspell | Forbidden words with suggestions (`word->replacement`) in string literals, templates, JSX text. Single words only. | **10.7.0 (2026-12-02)**; 1.7k stars. | MIT | None. | Node ≥22. | **USE NOW for JS strings** inside the ESLint chokepoint (unchanged). |
| **Vale**: https://github.com/vale-cli/vale | Prose linter: `substitution`/`existence` rules, `reject.txt` vocabularies, stdin, JSON. **3.32: `vale audit`, doc-comment scope. 3.33.1: missed-match bug (since 3.30.0) fixed, `--no-skip`. 3.33.2: `vale sync` security fix.** | **v3.33.2 (2026-12-26)**; 6.6k stars. **PyPI at 3.31.0.0** (has the missed-match bug). | MIT | None at lint time; `vale sync` downloads only when configured. | One Go binary (winget/choco/scoop or the GitHub zip). | **USE NOW** for HTML/Markdown and `visible_text` output via stdin. **Pin ≥ 3.33.2 from GitHub/winget**, not PyPI until it catches up. Use `--no-skip` in the test. |
| **ESLint `no-restricted-syntax`** | AST selectors with regex on string nodes; handles phrases. | ESLint 10.17. | MIT | None. | — | **USE WHEN** a retiring term is a phrase (unchanged). |

_Also checked:_ textlint, alex, codespell: **SKIP** (unchanged).

## 10. NEW: logo and icon production (SVG → full icon set, local only)

**What RW needs, from the primary sources.** The W3C manifest spec defines the maskable **safe zone as "a centrally
positioned circle, with radius 2/5 (40%) of the minimum of the icon's width and height"**. A 512 px maskable icon must
keep everything important inside a 409.6 px circle. The Evil Martians favicon guide (dated 2026-01-21) recommends this
set: `favicon.ico` (32×32), `icon.svg` (with a dark-mode `<style>`), `apple-touch-icon.png` 180, `icon-192.png`,
`icon-512.png`, and a **separate** `icon-mask.png` 512 with `"purpose": "maskable"`. web.dev advises against
`"any maskable"` on one file. **RW's `manifest.json` today has `"purpose": "any maskable"` on both icons**, so the
split is the task. Lighthouse no longer audits manifests (PWA category removed in v12). The manual check is Chrome/Edge
DevTools → Application → Manifest → "Show only the minimum safe area for maskable icons".

| Tool | What it does | Maturity | License | Data off the PC | Windows footprint | Verdict |
|---|---|---|---|---|---|---|
| **Playwright Python** (already installed): https://playwright.dev/python/ | Render the SVG at every size with the browser's own renderer: an HTML page with the SVG at N×N, then `screenshot(omit_background=True)` (transparent) or with a background colour; padded maskable variant by CSS; **the 1200×630 social-sharing image** from an HTML card. | 1.66.1; RW has 1.64.1. | Apache-2.0 | None. | None new. | **USE NOW** as the renderer in a `tools/make_icons.py`. |
| **Pillow**: https://github.com/python-pillow/Pillow (PyPI `pillow`) | Writes a multi-size `favicon.ico` (`save(..., sizes=[(16,16),(32,32),(48,48)])`, PNG-in-ICO by default); pads and flattens; **the safe-zone check**: fail if any pixel that differs from the background lies more than 0.4 × size from the centre. | Since 2010; **13.0.0 (2026-10-16)**, needs Python ≥3.11 (RW: 3.14); 14.2k stars. | MIT-CMU (HPND) | None. | One wheel, ~7 MB (cp314 win_amd64). Not yet in RW's venv. | **USE NOW**, one new pinned dependency (`pillow==13.0.0`), Ron's call. The check belongs in the test tiers, so a later logo change can't break the safe zone silently. |
| **resvg** CLI: https://github.com/linebender/resvg | A standalone, exact SVG renderer (SVG → PNG at a given width), no browser. | Since 2016; **v0.51.0 (2026-12-07)**, monthly; 4.3k stars. Prebuilt `resvg-win-x86_64.zip` (1.8 MB). | Apache-2.0 (repo; "MIT OR Apache-2.0" per crate, not re-read) | None. | One exe. | **USE WHEN** Chromium's rendering differs between Playwright versions (icons that change every bump) or the SVG uses features Chrome renders oddly. A pinned exe gives byte-stable output. |
| **`@vite-pwa/assets-generator`**: https://github.com/vite-pwa/assets-generator | One SVG → `minimal-2023` preset: transparent 64/192/512 + `favicon.ico` (padding 5%), **maskable 512 (padding 30%, solid background)**, apple 180 (padding 30%). Standalone CLI `pwa-assets-generator` + config file; needs no Vite. | 2023-06; **2.0.0 (2026-09-12)**; 169 stars. | MIT | None (deps: sharp, sharp-ico, cac…; no network libraries). | Node ≥20.19 + sharp's prebuilt libvips (~tens of MB). | **WATCH / fallback**. It does the any/maskable split correctly, but adds a Node toolchain for a one-off job a 60-line Python script covers, and has no safe-zone *check* (fixed padding only). |
| **favicons** (itgalaxy): https://github.com/itgalaxy/favicons | Node library; full favicon/PWA set; `manifestMaskable` takes a **separate** maskable source image. README: "generates its icons locally". | Since 2014; **7.3.1 (2026-07-23)**; 1.2k stars. | MIT | None. | Node + sharp. | **SKIP**: a library (you write the Node script anyway), and the maskable art must be made separately. |

_Also checked:_ **pwa-asset-generator** 8.1.7 (2026-09-21, MIT, 3k stars; Puppeteer, "works fully offline"): its
manifest code emits the **same file** as both `purpose: "any"` and `purpose: "maskable"` with one padding (default 10%,
too tight for the 40% circle at the corners). **SKIP**. **favseed** 1.0.1 (npm, MIT, created 2026-11-22, **0 stars**):
it sizes the mark automatically to the safe circle ("finds the outermost opaque pixel"), which is a good idea to copy,
but its CLI's behaviour is UNVERIFIED and it declares `any maskable` by default. **WATCH (idea only)**. **realfavicon**
0.9.3 (RealFaviconGenerator's CLI, ISC): it depends on `open`, so it likely hands off to the website (UNVERIFIED).
**SKIP**. **maskable.app** (web; repo last pushed 2024-08): a manual preview, **SKIP** in favour of the DevTools
checkbox. **SVGO** 4.1.0: **USE WHEN** the source SVG needs cleaning before it ships as `icon.svg`. **cairosvg** 2.9.1
(LGPL, needs Cairo DLLs on Windows): **SKIP**. **resvg-py** 0.6.0: **SKIP** (the exe is simpler to pin).

## 11. NEW: colour-blindness simulation and contrast checks a headless-Chrome test can use

**The facts that decide this section.** (a) Chrome's DevTools Protocol has
**`Emulation.setEmulatedVisionDeficiency`** with types `none, blurredVision, reducedContrast, achromatopsia,
deuteranopia, protanopia, tritanopia`, no longer flagged experimental in the protocol JSON. Puppeteer's docs take a
screenshot after each call, so it applies to the rendered pixels. (b) axe-core's contrast rules read computed CSS, not
pixels, so **CVD emulation doesn't change axe's numbers**. Simulation answers "can these two states be told apart?",
and axe answers "does text meet 4.5:1?". Both are needed.

| Tool | What it does | Maturity | License | Data off the PC | Footprint | Verdict |
|---|---|---|---|---|---|---|
| **CDP vision-deficiency emulation via Python Playwright**: https://chromedevtools.github.io/devtools-protocol/tot/Emulation/#method-setEmulatedVisionDeficiency | `cdp = page.context.new_cdp_session(page); cdp.send("Emulation.setEmulatedVisionDeficiency", {"type": "deuteranopia"})`, then screenshot. Loop 4 themes × 4 types over the screens that use colour for meaning (sync tower red/green, badges, status). | In Chrome since 2020 (Puppeteer `emulateVisionDeficiency`); Chromium only. | (Chrome) | None. | None new. | **USE NOW**: a screenshot set for Ron to eyeball, and the input for an optional pixel check. |
| **axe-core `color-contrast`** (+ `color-contrast-enhanced` for AAA) | WCAG 2.x contrast of text vs. its computed background, per theme. | 4.14.1. | MPL-2.0 | None. | Already planned. | **USE NOW**: run axe once per theme (switch theme, rerun). |
| **Playwright `emulate_media`** | `color_scheme`, `forced_colors="active"` (Windows High Contrast), `contrast="more"` (`prefers-contrast`, Python since 1.51). | Built in. | Apache-2.0 | None. | None. | **USE WHEN** RW honours `prefers-contrast` / forced colours. A forced-colours screenshot pass is cheap insurance. |
| **ColorAide**: https://github.com/facelessuser/coloraide (PyPI `coloraide`) | Pure-Python colour library: `Color(x).filter('deutan'/'protan'/'tritan', amount, method='brettel'/'vienot'/'machado')`, WCAG 2.1 `contrast()`, ΔE distances. A test can read the theme tokens, simulate each CVD, and **fail when two meaning-carrying colours fall under a ΔE threshold**. | Since 2021; **8.20 (2026-12-28)**, very active; 372 stars. Python ≥3.11.5. | MIT | None. | One 0.4 MB pure-Python wheel. | **USE WHEN** the theme test should compute distinguishability, not just screenshot it. Better than pixel diffs, because it checks the palette itself. |

_Also checked:_ **DaltonLens-Python** 0.1.5 (last push 2021): **SKIP**, stale (ColorAide covers its methods).
**colour-science** 0.4.7: **SKIP**, heavy (NumPy/SciPy) for this need. **colorspacious** 1.1.2 (2018): **SKIP**.
**apca-w3** 0.1.9 (2022, "Limited W3 License"): **SKIP**. APCA isn't the standard RW must meet, and the license is
restrictive. **wcag-contrast** (npm, 2019): **SKIP**. **Chrome DevTools MCP `emulate`**: has no vision-deficiency
option (tool reference), so **SKIP** it for this.

---

## Sources

Registries and GitHub API (all read 2026-12-29):
- https://registry.npmjs.org/ — @playwright/cli, @playwright/mcp, chrome-devtools-mcp (per-version license), agent-browser, remotion, @remotion/cli, axe-core, @axe-core/playwright, @axe-core/cli, lighthouse, eslint, eslint-plugin-react-hooks, typescript (+ /7.1.2), typescript-language-server, @ast-grep/cli, knip, wrangler, @cloudflare/vitest-plugin, @anthropic-ai/claude-code, @anthropic-ai/claude-agent-sdk, @anthropic-ai/sandbox-runtime, cspell, @cspell/eslint-plugin, hyperframes, html-validate, pa11y, pwa-asset-generator, @vite-pwa/assets-generator, favicons, sharp, @resvg/resvg-js, svgo, png-to-ico, cli-real-favicon, realfavicon, @realfavicongenerator/generate-favicon, @realfavicongenerator/check-favicon, apca-w3, colorjs.io, wcag-contrast, color-blind, eslint-plugin-unused-imports, icon-gen, favseed, a11y-ja-mcp
- https://pypi.org/pypi/…/json — playwright, claude-agent-sdk, vale, pillow, cairosvg, daltonlens, colorspacious, resvg-py, resvg, pyvips, faster-whisper, shot-scraper, axe-playwright-python, codespell, coloraide, colour-science, svglib
- https://api.github.com/repos/ — microsoft/playwright-cli, ChromeDevTools/chrome-devtools-mcp, vercel-labs/agent-browser, remotion-dev/remotion, Leonxlnx/earshot, heygen-com/hyperframes, ggml-org/whisper.cpp, dequelabs/axe-core, dequelabs/axe-mcp-server-public, GoogleChrome/lighthouse, ast-grep/ast-grep, cloudflare/skills, anthropics/skills (+contents, commits), anthropics/claude-plugins-official (+contents, commits), anthropics/claude-code-action, vale-cli/vale (+releases), streetsidesoftware/cspell, digitalsamba/agent-video-toolkit (+releases), elegantapp/pwa-asset-generator, vite-pwa/assets-generator, itgalaxy/favicons, linebender/resvg (+releases), lovell/sharp, NotWoods/maskable, RealFaviconGenerator/core, facelessuser/coloraide (+docs listing), DaltonLens/DaltonLens-Python, html-validate/html-validate, svg/svgo, obra/superpowers (+releases), cevdetch/favseed, python-pillow/Pillow, microsoft/playwright-python (releases), FFmpeg/FFmpeg

Docs, READMEs, specs and release notes:
- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md (2.1.334–2.1.358)
- https://code.claude.com/docs/en/code-review-local.md · /ultrareview.md · /headless.md · /errors.md
- https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/.claude-plugin/marketplace.json; plugins/{claude-security,typescript-lsp,security-guidance,code-review}/.claude-plugin/plugin.json; plugins/security-guidance/README.md
- https://github.com/microsoft/playwright-cli/releases (v0.1.24–v0.1.27); https://raw.githubusercontent.com/microsoft/playwright-cli/main/README.md
- https://github.com/microsoft/playwright-python/releases (v1.65.3–v1.66.1); https://raw.githubusercontent.com/microsoft/playwright/main/docs/src/api/class-page.md (emulateMedia)
- https://github.com/ChromeDevTools/chrome-devtools-mcp/releases (1.14–1.17); README.md; LICENSE; docs/tool-reference.md
- https://raw.githubusercontent.com/ChromeDevTools/devtools-protocol/master/json/browser_protocol.json (Emulation domain)
- https://raw.githubusercontent.com/puppeteer/puppeteer/main/docs/api/puppeteer.page.emulatevisiondeficiency.md
- https://w3c.github.io/manifest/ ("Icon masks and safe zone")
- https://evilmartians.com/chronicles/how-to-favicon-in-2021-six-files-that-fit-most-needs (dated 2026-01-21)
- https://raw.githubusercontent.com/elegantapp/pwa-asset-generator/master/README.md and src/helpers/meta.ts
- https://raw.githubusercontent.com/vite-pwa/assets-generator/main/README.md, package.json, src/presets/minimal-2023.ts, src/api/defaults.ts
- npm readme of `favicons` 7.3.1; https://raw.githubusercontent.com/RealFaviconGenerator/core/main/README.md
- https://raw.githubusercontent.com/python-pillow/Pillow/main/docs/handbook/image-file-formats.rst (ICO)
- https://raw.githubusercontent.com/facelessuser/coloraide/main/docs/src/markdown/filters.md and contrast.md
- https://raw.githubusercontent.com/GoogleChrome/lighthouse/main/changelog.md (13.9.1; v12 PWA category removal)
- https://raw.githubusercontent.com/remotion-dev/remotion/main/LICENSE.md; https://www.remotion.dev/docs/telemetry
- https://hyperframes.heygen.com/privacy
- https://raw.githubusercontent.com/cloudflare/workers-sdk/main/packages/wrangler/telemetry.md; https://raw.githubusercontent.com/cloudflare/skills/main/README.md
- https://raw.githubusercontent.com/dequelabs/axe-mcp-server-public/main/README.md; https://www.deque.com/blog/axe-mcp-server-now-has-a-free-plan/
- https://ffmpeg.org/download.html
- npm readme of `html-validate` 11.30.0

Secondary (search results, used only where marked UNVERIFIED or as pointers):
- https://github.com/Maksim-Burtsev/merl/issues/1875 (TS 7.1.2 refused by typescript-language-server 6.1.0)
- https://github.com/microsoft/TypeScript/issues/64709 (7.1 API status)
- https://favseed.cevdet.ch/guides/maskable-icons
- https://aiparabellum.com/whats-new-in-claude-code-dec-14-20/
- https://agihunt.info/en/p/1a21ae68edeb7ca71aa87e27990 (a11y-ja-mcp)
