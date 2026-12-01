import time
from playwright.sync_api import Page, expect
from helpers import DOCTOR_REGISTER_URL

DOCTOR_LIST_URL = "https://dmh.ssserver.in/doctor"
# TODO: Replace with your SuperAdmin login URL and credentials
SUPERADMIN_LOGIN_URL = "https://dmh.ssserver.in/auth/admin"
SUPERADMIN_EMAIL = "admin@gmail.com"
SUPERADMIN_PASSWORD = "Admin@123"


def login_as_superadmin(page: Page):
    page.goto(SUPERADMIN_LOGIN_URL, wait_until="networkidle")
    email_box = page.get_by_placeholder("Email").or_(
        page.locator("input[type='email'], input[name*='email' i], input[name*='user' i]").first
    )
    password_box = page.get_by_placeholder("Password").or_(
        page.locator("input[type='password']").first
    )
    email_box.fill(SUPERADMIN_EMAIL)
    password_box.fill(SUPERADMIN_PASSWORD)
    page.get_by_role("button", name="Login").or_(
        page.get_by_role("button", name="Sign In").or_(
            page.locator("button[type='submit']").first
        )
    ).click()

    # Wait until redirected away from /auth/admin instead of hardcoding /dashboard
    page.wait_for_function("() => !window.location.pathname.includes('/auth/admin')", timeout=15000)
    page.wait_for_load_state("networkidle")

def delete_all_test_doctors(page: Page, name_filter: str = "Play Doctor"):
    """Search and delete test doctors created by automation."""
    login_as_superadmin(page)
    page.goto(DOCTOR_LIST_URL, wait_until="networkidle")

    # Filter by test doctor name if search input is available
    name_input = page.locator("input").first
    if name_input.is_visible():
        name_input.fill(name_filter)
        search_btn = page.get_by_role("button", name="Search")
        if search_btn.is_visible():
            search_btn.click()
            page.wait_for_load_state("networkidle")

    dialog_mask = page.locator(".p-dialog-mask")

    while True:
        # Ensure any open confirmation modal is closed first
        if dialog_mask.count() > 0 and dialog_mask.first.is_visible():
            yes_btn = page.locator(".p-dialog").get_by_role("button", name="Yes")
            if yes_btn.count() > 0 and yes_btn.first.is_visible():
                yes_btn.first.click()
            dialog_mask.first.wait_for(state="hidden", timeout=10000)

        rows = page.locator("table tbody tr").filter(has_text=name_filter)
        if rows.count() == 0:
            break

        # Target the trash icon button specifically
        delete_btn = rows.first.locator("button:has(.pi-trash)").first
        if delete_btn.count() == 0:
            delete_btn = rows.first.locator("button").last

        delete_btn.click()

        # Wait for the "Are You Sure?" modal and click "Yes"
        yes_btn = page.locator(".p-dialog").get_by_role("button", name="Yes")
        yes_btn.wait_for(state="visible", timeout=10000)
        yes_btn.click()

        # Wait for modal to close and table/network to settle
        dialog_mask.first.wait_for(state="hidden", timeout=10000)
        page.wait_for_timeout(500)

def test_doctor_registration(page: Page):
    """Positive Test: Valid doctor registration redirects away from /auth/doctor-register."""
    page.goto(DOCTOR_REGISTER_URL, wait_until="networkidle")

    unique_id = int(time.time())
    unique_mobile = f"9{str(unique_id)[-9:]}"

    page.get_by_role("textbox").first.fill("Play Doctor")
    page.get_by_role("spinbutton").fill(unique_mobile)
    page.get_by_role("textbox").nth(2).fill(f"doctor{unique_id}@test.com")
    page.get_by_role("textbox").nth(3).fill("Test!234")
    page.get_by_role("textbox").nth(4).fill("Test!234")

    page.get_by_role("button", name="Sign Up").click()

    expect(page).not_to_have_url(DOCTOR_REGISTER_URL, timeout=10000)


def test_doctor_registration_empty_form_blocked(page: Page):
    """Negative Test: Submitting an empty doctor registration form keeps user on register page."""
    page.goto(DOCTOR_REGISTER_URL, wait_until="networkidle")
    sign_up_btn = page.get_by_role("button", name="Sign Up")
    if sign_up_btn.is_enabled():
        sign_up_btn.click()

    expect(page).to_have_url(DOCTOR_REGISTER_URL)


def test_doctor_registration_invalid_mobile_and_email_blocked(page: Page):
    """Negative Test: Short mobile number and invalid email block doctor registration."""
    page.goto(DOCTOR_REGISTER_URL, wait_until="networkidle")

    page.get_by_role("textbox").first.fill("Invalid Format Doctor")
    page.get_by_role("spinbutton").fill("123")
    page.get_by_role("textbox").nth(2).fill("not-an-email")
    page.get_by_role("textbox").nth(3).fill("Test!234")
    page.get_by_role("textbox").nth(4).fill("Test!234")

    sign_up_btn = page.get_by_role("button", name="Sign Up")
    if sign_up_btn.is_enabled():
        sign_up_btn.click()

    expect(page).to_have_url(DOCTOR_REGISTER_URL)


def test_cleanup_play_doctors(page: Page):
    """Cleanup test: Remove Play Doctor test entries."""
    delete_all_test_doctors(page, name_filter="Play Doctor")