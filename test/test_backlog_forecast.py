# Tests for tools/backlog_report.py's forecasts and charts — the launch counted by section (#156, sprint 16).
# tags: backlog, tooling, tier 1
# covers: tools/backlog_report.py, tools/todo_file.py
# Run: .venv/Scripts/python.exe test/test_backlog_forecast.py
#
# Light on purpose (the plan's technical choice 1): every test here is a pure function on made-up records, snapshots
# and texts — no git history — so changing the report costs seconds here; test_backlog_report.py's real-history tests
# are the slow ones.
#
# "The launch" (Ron, 2026-12-25 — the sprint-16 check-in's first answer) = what must ship: the current sprint + Before
# launch (before 2026-12-22: Up next and Before public launch); "if it fits" beside it everywhere, as a second figure.
import datetime as dt
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
spec = importlib.util.spec_from_file_location("backlog_report", os.path.join(ROOT, "tools", "backlog_report.py"))
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402  (the screen tests' harness: stable IDs, one summary line)


def day(d, hour=12):
    return dt.datetime(2026, 12, d, hour)


def rec(name, arrived, section, done_at=None):
    r = br.Rec(name, arrived, 'id', section)
    r.done_at = done_at
    return r


# One made-up week (Mon Dec 14 is the Monday): the history starts Thu Dec 10.
#   K stays in Before launch · P is filed in the Backlog (Dec 11) and placed in Before launch at the grooming (Tue Dec 15)
#   I moves from After launch into the launch (Wed Dec 16) · O moves out to After launch (Wed Dec 16)
#   D is done (Thu Dec 17) · N is filed straight into the current sprint (Tue Dec 15) · F sits in "if it fits"
#   Q is placed from the Backlog on Tuesday and moved out on Wednesday (the 12-22 grooming, then the move)
K = rec('K', day(10), 'before_launch')
P = rec('P', day(11), 'backlog')
I = rec('I', day(10), 'after_launch')
O = rec('O', day(10), 'before_launch')
D = rec('D', day(10), 'before_launch', done_at=day(17, 10))
N = rec('N', day(15, 9), 'sprint')
F = rec('F', day(10), 'if_it_fits')
Q = rec('Q', day(11), 'backlog')
WEEK = [K, P, I, O, D, N, F, Q]
SNAPS = [
    (day(10), [(K, 'before_launch'), (I, 'after_launch'), (O, 'before_launch'), (D, 'before_launch'), (F, 'if_it_fits')]),
    (day(11), [(K, 'before_launch'), (P, 'backlog'), (I, 'after_launch'), (O, 'before_launch'), (D, 'before_launch'),
               (F, 'if_it_fits'), (Q, 'backlog')]),
    (day(15), [(K, 'before_launch'), (P, 'before_launch'), (I, 'after_launch'), (O, 'before_launch'),
               (D, 'before_launch'), (N, 'sprint'), (F, 'if_it_fits'), (Q, 'before_launch')]),
    (day(16), [(K, 'before_launch'), (P, 'before_launch'), (I, 'before_launch'), (O, 'after_launch'),
               (D, 'before_launch'), (N, 'sprint'), (F, 'if_it_fits'), (Q, 'after_launch')]),
    (day(18), [(K, 'before_launch'), (P, 'before_launch'), (I, 'before_launch'), (O, 'after_launch'), (N, 'sprint'),
               (F, 'if_it_fits'), (Q, 'after_launch')]),
]


# ---------- step 1: the section list = the seven sections ----------

SEVEN = ['Current sprint', 'Before launch', 'Before launch, if it fits', 'After launch', 'Watching', 'Someday', 'Backlog']


def seven_sections():
    check([name for _, name in br.SECTIONS] == SEVEN, f"the report's sections are the seven of TODO.md: {br.SECTIONS}")
    check(br.section_of('## 🔝 Up next') == 'up_next' and br.section_of('## 🚀 Before public launch') == 'before_launch',
          "the old names still map, for the history")
    check(set(br.LAUNCH) == {'sprint', 'up_next', 'before_launch'} and set(br.FITS) == {'if_it_fits'},
          f"the launch = the current sprint + Before launch (and the old Up next); if it fits beside it: "
          f"{br.LAUNCH} / {br.FITS}")
    html = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18))[0]
    table = re.search(r'<h2>Open tasks by section</h2>\s*<table>(.*?)</table>', html, re.S).group(1)
    rows = re.findall(r'<tr><td>(.*?)</td>', table)
    check(rows == SEVEN, f"the section table has the seven rows, no 'Up next': {rows}")
test("BKLG-016", "the report's section list is the seven sections of TODO.md; the old names map for the history",
     seven_sections)


# ---------- step 2: comings and goings, by membership on each day ----------

def comings_and_goings():
    got = br.launch_since(WEEK, SNAPS, dt.date(2026, 12, 14))
    want = {'before': 3, 'now': 4, 'came_in': 4, 'done': 1, 'moved_out': 2}
    check({k: got[k] for k in want} == want,
          f"K O D before; K P I N now; P, I, N and Q came in; D done; O and Q out (Q both ways, counted day by day): {got}")
    check(got['now'] - got['before'] == got['came_in'] - got['done'] - got['moved_out'],
          "the change is exactly came in − done − moved out")
    fits = br.launch_since(WEEK, SNAPS, dt.date(2026, 12, 14), br.LAUNCH + br.FITS)
    check(fits['before'] == 4 and fits['now'] == 5, f"with if it fits too, F counts in both: {fits}")
    s = br.summarize(WEEK, SNAPS)
    check(s['launch_came_in'] == 4, f"the launch's arrivals over the history count P (placed from the Backlog): "
          f"{s['launch_came_in']}")
test("BKLG-017", "came in / done / moved out of the launch: placed from the Backlog and moved in count as came in",
     comings_and_goings)


def last_monday():
    check(br.last_monday(dt.date(2026, 12, 25)) == dt.date(2026, 12, 21), "a Friday → that week's Monday")
    check(br.last_monday(dt.date(2026, 12, 27)) == dt.date(2026, 12, 21), "a Sunday → that week's Monday")
    check(br.last_monday(dt.date(2026, 12, 28)) == dt.date(2026, 12, 21), "on a Monday (the grooming) → the Monday before")
test("BKLG-025", "'since last Monday': on a Monday, the Monday before", last_monday)


# ---------- step 3: the forecast by count ----------

def by_count():
    check(abs(br.forecast_by_count(60, 4.8) - 12.5) < 1e-9 and br._whole(12.5) == 13,
          f"60 open at 4.8 done a week → about 13 weeks: {br.forecast_by_count(60, 4.8)}")
    check(br.forecast_by_count(60, 0) is None, "nothing done yet → no figure, no division by zero")
    html = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18))[0]
    panel = re.search(r'<section class="panel" id="forecast">(.*?)</section>', html, re.S).group(1)
    check('By count:' in panel and 'measured Dec 10 – Dec 18' in panel,
          f"the forecast by count names the period its pace was measured over: {panel}")
    s = br.summarize(WEEK, SNAPS)
    s['launch_done_rate'] = 0
    fc = br.forecast(s, br.day_states(WEEK, SNAPS), dt.date(2026, 12, 18))
    check('no pace measured yet' in br.forecast_panel(s, fc), "0 done: says no pace measured yet")
test("BKLG-018", "the forecast by count: open launch tasks ÷ the launch's own done rate, its period named",
     by_count)


# ---------- step 4: the forecast by size ----------

def todo_text(*sections):
    out = ['# TODO', '']
    for title, tasks in sections:
        out += [f'## {title}', '']
        for lv, name, tid, size, done_ in tasks:
            out += ['#' * lv + ' ' + ('✅ ' if done_ else '') + name, f'<!-- id {tid} -->']
            if size:
                out.append(f'<!-- review #{tid[-3:]} | size={size} -->')
            out += ['', f'_Why it matters:_ Why {name}.', '']
    return '\n'.join(out)


SIZED = todo_text(
    ('Current sprint', [(3, 'Card A', '20261201-0001', 'S', False), (4, 'Sub A1', '20261201-0002', 'M', False)]),
    ('Before launch', [(3, 'Holder H', '20261201-0003', None, False), (4, 'Sub H1', '20261201-0004', 'L', False),
                       (3, 'Lone U', '20261201-0005', None, False), (3, 'Finished X', '20261201-0006', 'L', True),
                       (3, 'Big Y', '20261201-0007', 'L+', False)]),
    ('Before launch, if it fits', [(3, 'Small Z', '20261201-0008', 'S-', False)]),
    ('🗄️ After launch', [(3, 'Later W', '20261201-0009', 'L', False)]))


def by_size():
    sz = br.size_days(SIZED)
    want = {'sprint': 2.0, 'before_launch': 0 + 4 + 1.5 + 0 + 5, 'if_it_fits': 0.375, 'after_launch': 4}
    check(sz['problem'] is None and all(abs(sz['by_section'].get(k, 0) - v) < 1e-9 for k, v in want.items()),
          f"S ½ + M 1½; a holder 0 + its L 4, a lone unsized task as M 1½, a ✅ task 0, L+ 5; S− ⅜: {sz}")
    check(sz['unsized'] == ['Lone U'], f"the one launch task with no size is named: {sz['unsized']}")
    import todo_file as tf
    check(tf.SIZE_DAYS == {'S-': .375, 'S': .5, 'S+': .625, 'M-': 1.125, 'M': 1.5, 'M+': 1.875, 'L-': 3, 'L': 4,
                           'L+': 5} and set(tf.SIZE_DAYS) == set(tf.SIZES),
          "the sizes as days, ± a quarter — one table, every size")
    bad = br.size_days('# TODO\n\n## Before launch\n\n### No why line\n')
    check(bad['problem'] and 'line 5' in bad['problem'] and bad['by_section'] == {},
          f"a TODO.md the reader can't place: said, with its line; nothing guessed: {bad}")
    real = br.size_days(open(os.path.join(ROOT, 'TODO.md'), encoding='utf-8').read())
    check(real['problem'] is None and real['by_section'].get('before_launch', 0) > 0,
          f"today's TODO.md reads: {real['problem']} {real['by_section']}")
    s = br.summarize(WEEK, SNAPS)
    fc = br.forecast(s, br.day_states(WEEK, SNAPS), dt.date(2026, 12, 18), todo_text=SIZED)
    panel = br.forecast_panel(s, fc)
    check('By size:' in panel and '13 days of work' in panel and '1 task has no size yet, counted as M' in panel
          and 'Lone U' in panel, f"the panel: days of work for the launch (2 + 10½), the unsized task named: {panel}")
test("BKLG-019", "the forecast by size: each task's own size as days; a holder 0, a lone unsized task M and named",
     by_size)

done()
