# Screen test: the Collections filter lists the library's Kindle collections by name.
# tags: filters, collections, tier 2
# covers: readerwrangler.js, test/fixtures/small-fixture.json
# Run: py tools/run_tests.py --id COLLFILTER-001     (or directly with the venv's Python)
#
# 2026-12-27 (Ron's third look at #138's colours): More filters ▸ Collections showed one BLANK line. The test library's
# collections were plain names (`collections: ['Favorites']`); every real version stores them as {id, name} — what the
# collections fetcher writes (amazon-collections-fetcher.js) — and every reader reads `.name`. The fixture now has the
# real shape (test/fixtures/make-small-fixture.js), with the same two collections: Favorites and To Read Soon.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, FIXTURE, LIMIT_MS, LIMIT_S, App   # noqa: E402

with App() as app:
    page = app.page
    n0 = len(app.console)
    app.restore(FIXTURE)
    app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)

    def lists_the_collections():
        page.locator('button[title="Show additional filters"]').first.click()
        page.locator('[role="dialog"][aria-label="More filters"]').first.wait_for(state="visible", timeout=LIMIT_MS)
        page.locator('button[title^="Filter by Kindle Collection"]').first.click()
        menu = page.locator('[role="menu"][aria-label="Collections"]').first
        menu.wait_for(state="visible", timeout=LIMIT_MS)
        names = [t.strip() for t in menu.locator("label").all_inner_texts()]
        check([n for n in names if n != "(Not in collection)"] == ["Favorites", "To Read Soon"],
              f"the Collections filter lists {names}")
        check("" not in names, f"a blank line in the Collections filter: {names}")
    test("COLLFILTER-001", "More filters ▸ Collections lists the library's collections by name — Favorites and To Read Soon "
         "(no blank line)", lists_the_collections)

done()
