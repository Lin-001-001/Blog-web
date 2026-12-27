"""Capture the evidence screenshots used in the PDF report.

Prerequisites:
    python manage.py migrate
    python manage.py seed_demo
    python manage.py runserver          (in another terminal)

Run from the project folder (next to manage.py):
    python scripts/capture_evidence.py

The script drives the locally installed Chrome/Edge in headless mode and saves
PNG files into ./evidence/.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evidence"
OUT.mkdir(exist_ok=True)

TIM_PASSWORD = "tim-blog-2026"
KAI_PASSWORD = "kai-blog-2026"

REVISED_TITLE = "Why I started this blog (revised for autumn)"

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
]


def find_browser():
    for candidate in BROWSER_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def shot(page, name):
    page.wait_for_load_state("networkidle")
    page.screenshot(path=str(OUT / name), full_page=True)
    print(f"saved evidence/{name}  ({page.url})")


def sign_in(page, username, password):
    page.goto(f"{BASE_URL}/accounts/login/", wait_until="networkidle")
    page.fill("#id_username", username)
    page.fill("#id_password", password)
    page.click(".auth-card button[type=submit]")
    page.wait_for_load_state("networkidle")


def main():
    executable = find_browser()
    if executable is None:
        sys.exit("Chrome or Edge was not found. Install one or edit BROWSER_CANDIDATES.")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable, headless=True)

        # ---------- 1. Guest: public homepage and article ----------
        guest = browser.new_context(viewport={"width": 1280, "height": 900})
        page = guest.new_page()
        page.goto(f"{BASE_URL}/", wait_until="networkidle")
        assert "Hi, I’m Tim" in page.content() or "Hi, I'm" in page.content()
        shot(page, "01_home_guest.png")

        page.click(".post-title a >> nth=-1")  # older post, id 1
        page.wait_for_load_state("networkidle")
        print("guest detail url:", page.url)
        assert "Edit this post" not in page.content()
        shot(page, "02_detail_guest.png")

        # Guest tries to open the edit page -> redirected to sign in
        page.goto(f"{BASE_URL}/posts/1/edit/", wait_until="networkidle")
        print("guest edit redirects to:", page.url)
        shot(page, "03_guest_redirected_to_login.png")
        guest.close()

        # ---------- 2. Owner Tim: edit the existing title and save ----------
        tim = browser.new_context(viewport={"width": 1280, "height": 900})
        page = tim.new_page()
        sign_in(page, "tim", TIM_PASSWORD)
        page.goto(f"{BASE_URL}/posts/1/edit/", wait_until="networkidle")
        assert page.input_value("#id_title") == "Why I started this blog"
        shot(page, "04_owner_edit_form.png")

        page.fill("#id_title", REVISED_TITLE)
        page.click(".form-card button[type=submit]")
        page.wait_for_load_state("networkidle")
        print("after save url:", page.url)
        assert page.url.rstrip("/").endswith("/posts/1")
        assert REVISED_TITLE in page.content()
        shot(page, "05_owner_edit_saved.png")

        page.goto(f"{BASE_URL}/", wait_until="networkidle")
        assert REVISED_TITLE in page.content()
        shot(page, "06_home_after_edit.png")

        # Admin list showing the same row (same pk, same owner, new title).
        # Tim is already signed in as a superuser, so the admin opens directly.
        page.goto(f"{BASE_URL}/admin/blogs/blogpost/", wait_until="networkidle")
        assert REVISED_TITLE in page.content()
        shot(page, "07_admin_posts.png")
        tim.close()

        # ---------- 3. Kai: tries the same edit -> 403, post unchanged ----------
        kai = browser.new_context(viewport={"width": 1280, "height": 900})
        page = kai.new_page()
        sign_in(page, "kai", KAI_PASSWORD)
        response = page.goto(f"{BASE_URL}/posts/1/edit/", wait_until="networkidle")
        print("kai edit status:", response.status, page.url)
        assert response.status == 403
        shot(page, "08_kai_edit_forbidden.png")

        # Kai can still read the post; the revised title is intact and no edit button
        page.goto(f"{BASE_URL}/posts/1/", wait_until="networkidle")
        assert REVISED_TITLE in page.content()
        assert "Edit this post" not in page.content()
        shot(page, "09_kai_detail_unchanged.png")

        # Kai's edit view for his own new post page is still available
        page.goto(f"{BASE_URL}/posts/new/", wait_until="networkidle")
        shot(page, "10_kai_new_post_form.png")
        kai.close()

        browser.close()
    print("Done. Screenshots are in", OUT)


if __name__ == "__main__":
    main()
