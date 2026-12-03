# Tests: every site page's footer has a "Contact" link to the Security page's Contact section, and that section exists.
# tags: site, tier 1
# covers: index.html, features.html, tutorials.html, security.html
# Run: python test/test_site_contact.py
#
# 2026-12-02 (outside review 4, §2.6 item 11; Ron: "Please add that contact link in the footer"): the email address was
# only on the Security page, and the footers offered only "Report an Issue" (GitHub — it needs an account), so a
# newcomer stuck at setup had no way to say so. The address stays on one page (spam robots harvest any page anyway);
# every footer now links to it.
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402

FOOTER_PAGES = ("index.html", "features.html", "tutorials.html")


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def footers_link_to_contact():
    missing = []
    for page in FOOTER_PAGES:
        footer = re.search(r"<footer\b.*?</footer>", read(page), re.S)
        if not footer or not re.search(r'<a href="security\.html#contact"[^>]*>Contact</a>', footer.group(0)):
            missing.append(page)
    check(not missing, f"footers without a Contact link to security.html#contact: {missing}")
test("CONTACT-001", "every site page's footer links to the Security page's Contact section", footers_link_to_contact)


def contact_section_exists():
    page = read("security.html")
    check(re.search(r'id="contact"', page), "security.html has no element with id=\"contact\"")
    check("contact@readerwrangler.com" in page, "the Security page's Contact section lost the email address")
test("CONTACT-002", "the Security page has the Contact section the footers point to, with the address", contact_section_exists)

done()
