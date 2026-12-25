// tools/build/tailwind.config.js — the styles built ahead of time (TODO "Faster loading", step 2; 2026-11-11). The pages
// used to load Tailwind's in-browser style builder (cdn.tailwindcss.com, which serves 3.4.17) and write these styles on
// every load; now tools/build.py builds them once into dist/tailwind.css with the same Tailwind, pinned in package.json.
// Default settings, as the in-browser builder used — but for the TEXT colours (below). The files to read for class names
// come from tools/build.py (RW_TW_FILES: every tracked page and script at the project root, from git — so the commit
// check, which builds from the staged copies, reads exactly the same set).
'use strict';

// 7.38.0 (TODO #063 "Dark theme…", Decided item 3 — Ron: "fix by naming colours, not by adding override rules"; sprint 16,
// "text colours named now and their override rules gone") - every Tailwind TEXT colour the app uses is a theme NAME
// (readerwrangler.css defines each in all four themes; test_theme_names.py checks it). Before, Dark and the two
// high-contrast themes copied a colour by hand for each class (`.text-gray-400 { color: #94a3b8 !important }` …), ~95
// rules that had drifted from the palettes, and any class missing from a list stayed its Light colour — dark blue on navy.
// Light's grey text (text-gray-400, 2.54:1 on white) becomes the theme's muted grey (4.6+). Each name keeps its Light
// colour as the fallback for the pages that load these styles but not readerwrangler.css (security.html, reset.html).
// Hover colours (hover:text-*) follow, as Tailwind builds them from the same table. Backgrounds and borders keep
// Tailwind's own colours: one grey plays several roles there (a panel; a hover), so their per-theme rules stay, pointed
// at names (readerwrangler.css).
const name = (v, light) => `var(${v}, ${light})`;
const muted = name('--text-muted', '#57667a'), secondary = name('--text-secondary', '#475569');
const primary = name('--text-primary', '#1e293b'), accent = name('--text-accent', '#1d4ed8');
const accentStrong = name('--text-accent-strong', '#1e3a8a'), danger = name('--text-danger', '#b91c1c');
const success = name('--text-success', '#166534'), warning = name('--text-warning', '#92400e');
const disabled = name('--text-disabled', '#a8b3c2'), star = name('--star-color', '#eab308');
const shades = (map) => Object.fromEntries(Object.entries(map).flatMap(([v, ns]) => ns.map(n => [n, v])));

module.exports = {
    content: (process.env.RW_TW_FILES || '').split('\n').filter(Boolean),
    theme: {
        extend: {
            textColor: {
                // the greyed-out grey (text-gray-300: "can't", with cursor-not-allowed) stays visibly paler than muted
                gray: { 300: disabled, 400: muted, 500: muted, 600: secondary, 700: primary, 800: primary, 900: primary },
                slate: { 400: muted, 500: muted, 600: secondary, 700: primary, 800: primary, 900: primary },
                blue: shades({ [accent]: [400, 500, 600, 700], [accentStrong]: [800, 900] }),
                indigo: shades({ [accent]: [500, 600, 700], [accentStrong]: [800, 900] }),
                purple: shades({ [accent]: [500, 600, 700], [accentStrong]: [800, 900] }),
                red: shades({ [danger]: [500, 600, 700, 800, 900] }),
                green: shades({ [success]: [500, 600, 700, 800, 900] }),
                amber: shades({ [warning]: [500, 600, 700, 800, 900] }),
                orange: shades({ [warning]: [500, 600, 700, 800, 900] }),
                yellow: { 400: star, 500: star, 600: warning, 700: warning, 800: warning, 900: warning },
            },
        },
    },
};
