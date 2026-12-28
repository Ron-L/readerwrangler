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
# No weeks figure by count (Ron, 2026-12-28 — plan-156 decided item 6): it assumed nothing new comes in, while more came
# in than got done. The two rates side by side instead.

def by_count():
    check(not hasattr(br, 'forecast_by_count'), "no weeks-by-count function is left to call")
    s = br.summarize(WEEK, SNAPS)
    html = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18))[0]
    panel = re.search(r'<section class="panel" id="forecast">(.*?)</section>', html, re.S).group(1)
    # "on average since <the history's first day>" (Ron, 2026-12-28): the period is in the sentence, never hard-coded
    want = (f'<b>By count:</b> {s["launch_open"]} tasks; on average since Dec 10, {s["launch_done_rate"]:.1f} a week get '
            f'done and {s["launch_came_rate"]:.1f} a week come in.</p>')
    check(want in panel, f"by count: the open tasks and the two rates since the history's first day: {want!r} in {panel}")
    check('(measured' not in panel, f"no bracketed period after it: {panel}")
    check('week' not in panel.replace(' a week', ''), f"no weeks figure anywhere in the panel: {panel}")
    s['launch_done_rate'] = 0
    fc = br.forecast(s, br.day_states(WEEK, SNAPS), dt.date(2026, 12, 18))
    check('since Dec 10, 0.0 a week get done' in br.forecast_panel(s, fc), "nothing done yet: the rate says so, as a rate")
test("BKLG-018", "the forecast by count: the open launch tasks and the two rates side by side, never weeks",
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
    # Days read as days (Ron, 2026-12-28 — plan-156 decided item 7), and "if it fits" in one shape wherever it repeats
    check('(2 days in the current sprint, 11 in Before launch)' in panel, f"the split reads as days: {panel}")
    check('With “if it fits”: 13 (0.5 more).' in panel, f"by size, with if it fits: the total and how much more: {panel}")
    by = fc['by_section']
    check(f'With “if it fits”: {s["fits_open"]} ({by["if_it_fits"]} more).' in panel and '“if it fits” ' + str(
          by['if_it_fits']) + ')' not in panel, f"the headline: the total with if it fits and how many more: {panel}")
test("BKLG-019", "the forecast by size: each task's own size as days; a holder 0, a lone unsized task M and named",
     by_size)


# ---------- steps 5 and 6: the sprint log, the velocity chart, velocity in the forecast ----------
# The log is Ron's private file (it notes his schedule): only its numbers table is read, and only planned days, done
# days and velocity per sprint may reach the page — never its notes, goals or dates (Ron, 2026-12-25, answer 5).

SECRET = 'ZEBRAMARKER'
PROSE = ("| Sprint | Dates | Ron's days | Goal | Planned | Done | Carried over | Done ÷ planned | Velocity | Notes |\n"
         "|---|---|---|---|---|---|---|---|---|---|\n"
         f"| 15 | 12-22 (Tue) {SECRET}DATE | ~8 planned, ~2 used | {SECRET}GOAL | ≈ 10½ days | All 3 | none | 100 % | "
         f"not meaningful | {SECRET}NOTES Company Christmas. |\n")


def log(*rows, header="| Sprint | Planned days | Done days | Ron's days used |"):
    return (PROSE + "\n**Numbers for the backlog report**\n\n" + header + "\n|---|---|---|---|\n"
            + "".join(f"| {' | '.join(r)} |\n" for r in rows))


def sprint_log():
    sprints, notes = br.read_sprint_log(log(('13', '4', '3', '2'), ('14', '6', '6.5', '1.5'), ('15', '11.5', '11.5', '2')))
    check([(x['sprint'], x['planned'], x['done'], x['used']) for x in sprints] ==
          [(13, 4, 3, 2), (14, 6, 6.5, 1.5), (15, 11.5, 11.5, 2)] and notes == [],
          f"three rows of the numbers table → three sprints: {sprints} {notes}")
    sprints, notes = br.read_sprint_log(log(('15', '~8', '11.5', '2'), ('16', '12', '', '')))
    check(sprints == [] and notes == ["sprint 15: “Planned days” isn’t a number — left out",
                                      "sprint 16 isn’t finished yet — left out"],
          f"a cell that isn't a number: the row is named and left out, never guessed: {notes}")
    sprints, notes = br.read_sprint_log(None)
    check(sprints == [] and notes == ['no sprint log on this PC'], f"no log file: said so: {notes}")
    sprints, notes = br.read_sprint_log(PROSE)
    check(sprints == [] and notes == ['the sprint log has no numbers table yet'],
          f"the readable table alone is never read for numbers: {notes}")
    html = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18), todo_text=SIZED,
                          log_text=log(('13', '4', '3', '2'), ('14', '6', '6.5', '1.5'), ('15', '11.5', '11.5', '2'),
                                       ('16', '~8', '', '')))[0]
    check(SECRET not in html, "nothing of the log's goals, notes or dates is on the page")
    check("Ron's days" not in html and 'days used' not in html,
          "and not Ron's days per sprint either: only planned, done and velocity")
test("BKLG-020", "the sprint log: its numbers table read, odd rows named and left out; nothing private on the page",
     sprint_log)


def velocity():
    one = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18), todo_text=SIZED, log_text=log(('15', '11.5', '11.5', '2')))[0]
    vel = re.search(r'<section class="panel" id="velocity">(.*?)</section>', one, re.S).group(1)
    check('<svg' not in vel and 'The velocity chart starts at 3 sprints (1 logged so far)' in vel,
          f"under 3 sprints: no chart, and a line saying when it starts: {vel}")
    check('isn’t measured yet (1 of 3 sprints logged)' in one and 'weeks at ~6 days a week' not in one,
          "…and the forecast by size gives days of work only, no weeks")
    rows = (('13', '4', '3', '2'), ('14', '6', '6.5', '1.5'), ('15', '11.5', '11.5', '2'))
    sprints, _ = br.read_sprint_log(log(*rows))
    check(abs(br.velocity(sprints) - 21 / 5.5) < 1e-9, f"velocity pooled: Σ done ÷ Σ Ron's days = 21 ÷ 5.5: "
          f"{br.velocity(sprints)}")
    three = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18), todo_text=SIZED, log_text=log(*rows))[0]
    vel = re.search(r'<section class="panel" id="velocity">(.*?)</section>', three, re.S).group(1)
    check(vel.count('<svg') == 1 and 'Planned (days of work)' in vel and 'Done (days of work)' in vel
          and 'Sprint 14' in vel and 'velocity: 4.3 days of work per day of yours' in vel,
          f"3 sprints: grouped bars, planned and done, each sprint's velocity on hover: {vel}")
    # 12½ days of work at 21 ÷ 5.5 a day of yours ≈ 3.3 of your days ≈ 0.5 weeks at ~6 days a week
    check('about 3 of your days at the measured pace (3.8 days of work per day of yours) ≈ 0.5 weeks at ~6 days a '
          'week' in three, f"from the third sprint the weeks come from the measured velocity: "
          f"{re.search(r'By size:.*?</p>', three).group(0)}")
test("BKLG-021", "the velocity chart from 3 sprints; the forecast by size in weeks only then, at the measured pace",
     velocity)


# ---------- step 7: the move's days shaded; the burn-ups (Ron, 2026-12-24) ----------

# A made-up move: three launch tasks on Dec 21; on Dec 23 one goes to "if it fits" and one to After launch.
A1, A2, A3 = rec('A1', day(20), 'before_launch'), rec('A2', day(20), 'before_launch'), rec('A3', day(20), 'before_launch')
MOVE = [A1, A2, A3]
MOVE_SNAPS = [(day(20), [(A1, 'before_launch'), (A2, 'before_launch'), (A3, 'before_launch')]),
              (day(23), [(A1, 'before_launch'), (A2, 'if_it_fits'), (A3, 'after_launch')]),
              (day(26), [(A1, 'before_launch'), (A2, 'if_it_fits'), (A3, 'after_launch')])]


def the_move_shaded():
    ev = [e for e in br.EVENTS if e[2] == 'The TODO move']
    check(len(ev) == 1 and ev[0][:2] == (dt.date(2026, 12, 22), dt.date(2026, 12, 24)),
          f"the move's days are an event, Dec 22 – Dec 24: {ev}")
    # No words about a drop (Ron, 2026-12-28): the launch's charts restate the move, so they show none
    check('on purpose' in ev[0][3] and 'drop' not in ev[0][3] and '63' not in ev[0][3] and '65' not in ev[0][3],
          f"its note says the move sorted on purpose, nothing about a drop, its counts never typed in: {ev[0][3]}")
    check('The TODO move' in (br.week_shade(dt.date(2026, 12, 21)) or ''), "the weekly charts shade the move's week")
    html = br.report_page(MOVE, MOVE_SNAPS, today=dt.date(2026, 12, 26))[0]
    hump = re.search(r'<h2>The hump.*?</section>', html, re.S).group(0)
    check('class="band"' in hump and 'The TODO move' in hump, "the hump shades and names the move")
    burn = re.search(r'id="burnup-launch".*?</section>', html, re.S).group(0)
    check('class="band"' in burn and 'The TODO move' in burn, "so does the launch's burn-up")
    note = re.search(r'<b>The TODO move</b>[^<]*', html).group(0)
    check('the launch: 0 came in, 0 done, 2 moved out' in note,
          f"the note gives the launch's comings and goings over the move, counted: {note}")
test("BKLG-022", "the TODO move's days are shaded and named on the charts; its counts come from the history",
     the_move_shaded)


def burn_ups():
    states = br.day_states(WEEK, SNAPS)
    launch = {d.day: (sc, dn) for d, sc, dn in br.burnup(states, br.LAUNCH)}
    check(launch[10] == (3, 0) and launch[15] == (6, 0) and launch[16] == (5, 0) and launch[18] == (5, 1),
          f"the launch's scope steps as tasks come in and move out; done climbs: {launch}")
    dones = [dn for _, _, dn in br.burnup(states, br.LAUNCH)]
    check(dones == sorted(dones), "the done line only ever climbs")
    every = {d.day: (sc, dn) for d, sc, dn in br.burnup(states)}
    check(every[10] == (5, 0) and every[15] == (8, 0) and every[18] == (8, 1),
          f"all tasks: everything filed so far, done or not, and what's done: {every}")
    html = br.report_page(WEEK, SNAPS, today=dt.date(2026, 12, 18))[0]
    for pid, title in (('burnup-launch', 'Burn-up: the launch'), ('burnup-all', 'Burn-up: all tasks')):
        sec = re.search(rf'id="{pid}">(.*?)</section>', html, re.S)
        check(sec and title in sec.group(1) and '<svg' in sec.group(1), f"the page has the chart {title!r}")
    sec = re.search(r'id="burnup-launch">(.*?)</section>', html, re.S).group(1)
    check('class="area"' in sec and 'If it fits too' in sec, "the launch's burn-up shows if it fits as a lighter band")
    hump = re.search(r'<h2>The hump.*?</section>', html, re.S).group(0)
    check('The launch (the current sprint and Before launch)' in hump and 'If it fits too' in hump,
          "the hump's launch line is the launch; if it fits beside it")
test("BKLG-024", "two burn-ups — the launch (if it fits a lighter band) and all tasks: scope steps, done climbs",
     burn_ups)


# The TODO move restated, not shown as a drop (Ron, 2026-12-28 — plan-156 decided item 8): on the launch's charts, a task
# the move (Dec 22-24) sorted OUT counts as never in the launch before it; one it sorted IN counts from the day it was
# filed. Only the move: a move out on any other day stays a real step; "Since Monday" still says what happened.
#   R stays in Before launch · S is sorted out to After launch in the move (Dec 23) · T is filed in the Backlog (Dec 19)
#   and placed in Before launch in the move (Dec 22) · M moves out on Dec 20, M2 on Dec 26 (both outside the move)
#   G is sorted from Before launch to "if it fits" in the move (Dec 23)
R, S_, T = rec('R', day(18), 'before_launch'), rec('S', day(18), 'before_launch'), rec('T', day(19, 9), 'backlog')
M, M2, G = rec('M', day(18), 'before_launch'), rec('M2', day(18), 'before_launch'), rec('G', day(18), 'before_launch')
SORT = [R, S_, T, M, M2, G]
SORT_SNAPS = [
    (day(18), [(R, 'before_launch'), (S_, 'before_launch'), (M, 'before_launch'), (M2, 'before_launch'),
               (G, 'before_launch')]),
    (day(19), [(R, 'before_launch'), (S_, 'before_launch'), (T, 'backlog'), (M, 'before_launch'),
               (M2, 'before_launch'), (G, 'before_launch')]),
    (day(20), [(R, 'before_launch'), (S_, 'before_launch'), (T, 'backlog'), (M, 'after_launch'),
               (M2, 'before_launch'), (G, 'before_launch')]),
    (day(22), [(R, 'before_launch'), (S_, 'before_launch'), (T, 'before_launch'), (M, 'after_launch'),
               (M2, 'before_launch'), (G, 'before_launch')]),
    (day(23), [(R, 'before_launch'), (S_, 'after_launch'), (T, 'before_launch'), (M, 'after_launch'),
               (M2, 'before_launch'), (G, 'if_it_fits')]),
    (day(26), [(R, 'before_launch'), (S_, 'after_launch'), (T, 'before_launch'), (M, 'after_launch'),
               (M2, 'after_launch'), (G, 'if_it_fits')]),
]


def the_move_restated():
    states = br.day_states(SORT, SORT_SNAPS)
    raw = {d.day: sc for d, sc, _ in br.burnup(states, br.LAUNCH)}
    check(raw[18] == 5 and raw[23] == 3, f"as recorded, the move shows as a drop: {raw}")
    fc = br.forecast(br.summarize(SORT, SORT_SNAPS), states, dt.date(2026, 12, 26))
    got = {d.day: sc for d, sc, _ in fc['burn']['launch']}
    # Dec 18: R M M2 (S and G sorted out, T not filed yet) · Dec 19: + T (from its filing day) · Dec 20: M moves out —
    # a real step · Dec 21-25: R T M2 · Dec 26: M2 moves out — a real step
    want = {18: 3, 19: 4, 20: 3, 21: 3, 22: 3, 23: 3, 24: 3, 25: 3, 26: 2}
    check(got == want, f"the launch as the move sorted it: S and G never in it, T from Dec 19, M and M2 still step: "
          f"{got}")
    fits = {d.day: sc for d, sc, _ in fc['burn']['fits']}
    check(fits[18] == 4 and fits[23] == 4 and fits[26] == 3,
          f"with if it fits: G was in it all along (to “if it fits” is no move out of it), S never: {fits}")
    check(fc['burn']['all'] == br.burnup(states), "all tasks: the sorting never moved it, nothing restated")
    w = fc['week']
    check((w['before'], w['now'], w['came_in'], w['moved_out']) == (4, 2, 1, 3),
          f"since Monday Dec 21, what happened: R S M2 G before; T came in; S, G and M2 moved out: {w}")
    html = br.report_page(SORT, SORT_SNAPS, today=dt.date(2026, 12, 26))[0]
    burn = ' '.join(re.search(r'id="burnup-launch".*?</section>', html, re.S).group(0).split())
    # No sentence about the drop's absence (Ron, 2026-12-28: no one has seen the chart with the drop)
    check('Before the TODO move' not in burn and 'as a drop' not in burn, f"no note about a drop: {burn[-600:]}")
    check('class="band"' in burn and 'The TODO move' in burn, "the band stays")
    early = br.forecast(br.summarize(WEEK, SNAPS), br.day_states(WEEK, SNAPS), dt.date(2026, 12, 18))
    check(early['burn']['launch'] == br.burnup(br.day_states(WEEK, SNAPS), br.LAUNCH),
          "a history that ends before the move: nothing restated")
test("BKLG-026", "the TODO move restated on the launch's charts: sorted out never in it, sorted in from its filing day; "
     "other moves out still step", the_move_restated)


# ---------- step 8: the pace reaches the TODO page through a small file ----------

def pace_file():
    import json
    import tempfile
    s = br.summarize(WEEK, SNAPS)
    fc = br.forecast(s, br.day_states(WEEK, SNAPS), dt.date(2026, 12, 18))
    data = br.pace_data(s, fc, dt.date(2026, 12, 19))
    check(data == {'measured': '2026-12-19', 'since': '2026-12-10', 'launch_done_per_week': round(s['launch_done_rate'], 2),
                   'launch_came_per_week': round(s['launch_came_rate'], 2),
                   'fits_done_per_week': round(s['fits_done_rate'], 2), 'velocity': None, 'sprints_logged': 0},
          f"the pace: the launch's done and came-in rates, the done rate with if it fits, the day measured, the "
          f"velocity once measured: {data}")
    path = os.path.join(tempfile.mkdtemp(prefix='rw-pace-'), 'backlog-pace.json')
    br.write_pace(path, data)
    check(json.load(open(path, encoding='utf-8')) == data, "written as the TODO page reads it")
    check(os.path.basename(br.PACE) == 'backlog-pace.json' and os.path.dirname(br.PACE) == os.path.dirname(br.OUT),
          "beside the report's page")
    ignored = open(os.path.join(ROOT, '.gitignore'), encoding='utf-8').read().splitlines()
    check('tools/backlog-pace.json' in ignored, "and never committed (.gitignore)")
test("BKLG-023", "the report writes its measured pace beside its page, for the TODO page", pace_file)

done()
