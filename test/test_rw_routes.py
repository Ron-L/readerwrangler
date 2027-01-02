# Tests for the screen tests' stand-in answers (test/ui/rw.py answer_route): a request whose page is already gone is left
# alone; every other error still fails loudly.
# tags: tooling, tier 1
# covers: test/ui/rw.py
# Run: .venv/Scripts/python.exe test/test_rw_routes.py
#
# 2027-01-01: since every page asks for codeset.js (the code-set task), the emergency tests — which open broken pages and
# close them at once — sometimes closed a page while its codeset.js request still waited for the stand-in's answer. The
# stand-in then answered a request that was gone, Playwright said "Route.fulfill: Route is already handled!", and the
# NEXT test's new page failed with it (EMERG-014, EMERG-017 — three times in two runs).
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
import rw                                # noqa: E402


class FakeRoute:
    def __init__(self, error=None):
        self.error, self.calls = error, []

    def fulfill(self, **kw):
        self.calls.append(("fulfill", kw))
        if self.error:
            raise rw.PlaywrightError(self.error)

    def abort(self, *a):
        self.calls.append(("abort", a))
        if self.error:
            raise rw.PlaywrightError(self.error)


def gone_page_left_alone():
    for msg in ("Route.fulfill: Route is already handled!",
                "Route.abort: Target page, context or browser has been closed"):
        r = FakeRoute(msg)
        try:
            rw.answer_route(r, status=204, body="")
            ok = True
        except Exception as e:  # noqa: BLE001
            ok = False
            msg = f"{msg} → raised {e}"
        check(ok and r.calls, f"a request whose page is gone is left alone: {msg}")


def other_errors_still_fail():
    r = FakeRoute("Route.fulfill: something else went wrong")
    raised = False
    try:
        rw.answer_route(r, status=204, body="")
    except rw.PlaywrightError:
        raised = True
    check(raised, "any other error is raised, never hidden")
    r = FakeRoute()
    rw.answer_route(r, abort=True)
    check(r.calls == [("abort", ())], f"abort=True aborts: {r.calls}")
    r = FakeRoute()
    rw.answer_route(r, status=200, body="x")
    check(r.calls == [("fulfill", {"status": 200, "body": "x"})], f"otherwise it fulfills with what it's given: {r.calls}")


test("ROUTE-001", "a stand-in answer to a request whose page is already gone is left alone (no 'already handled' "
     "failure in the next test)", gone_page_left_alone)
test("ROUTE-002", "every other error from a stand-in answer is still raised; abort and fulfill do what they're told",
     other_errors_still_fail)
done()
