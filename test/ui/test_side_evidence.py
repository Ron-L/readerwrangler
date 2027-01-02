# Screen test: when a step fails in a second browser, the failure shows THAT browser — its screenshot and its last
# console lines (test/ui/surfaces.py side_evidence).
# tags: theme, tooling, tier 2
# covers: test/ui/surfaces.py, test/ui/test_readable.py
# Run: py tools/run_tests.py --id SIDE-001     (or directly with the venv's Python)
#
# 2027-01-01 (Ron: "They are screenshotting the wrong browser… First fix that issue so you can then fix the real test
# issue"): the readability test's checks for windows that need a state of their own (READ-028–031) open a second browser
# for that state. They failed four times (12-30 twice, 2027-01-01 twice) and every failure screenshot showed the TEST TAB,
# which was fine — the second browser, where the step failed, was never photographed and its console never kept.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, App              # noqa: E402
import surfaces                          # noqa: E402

with App() as app:
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    ctx = surfaces.Ctx(app, FIXTURE)

    def evidence_from_the_failing_browser():
        p = surfaces._side_app(app, ctx)
        p.evaluate("() => console.error('side-evidence marker: the second browser said this')")
        failed = None
        try:
            p.locator('[role="dialog"][aria-label="A window that never opens"]').wait_for(state="visible", timeout=1500)
        except Exception as e:  # noqa: BLE001 — the deliberate failure
            failed = e
        check(failed is not None, "the step in the second browser should have failed")
        lines = surfaces.side_evidence(ctx, "SIDE-001 deliberate")
        shots = [ln.split("screenshot: ", 1)[1] for ln in lines if "screenshot: " in ln]
        check(len(shots) == 1 and os.path.exists(shots[0]) and os.path.getsize(shots[0]) > 1000,
              f"one screenshot of the second browser's page, saved: {lines}")
        check(any("side-evidence marker" in ln for ln in lines), f"its console line is in the evidence: {lines}")
        ctx.close_sides()
        check(surfaces.side_evidence(ctx, "SIDE-001 none open") == [], "with no second browser open: no evidence, no error")
    test("SIDE-001", "a step that fails in a second browser leaves that browser's screenshot and its last console lines",
         evidence_from_the_failing_browser)
done()
