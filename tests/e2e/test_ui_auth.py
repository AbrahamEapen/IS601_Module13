"""
Playwright E2E tests for login and registration UI flows.

Positive tests:
  - Register with valid data and confirm success message
  - Login with correct credentials and confirm success message / token stored

Negative tests:
  - Register with short password -> front-end error shown in UI
  - Login with wrong password -> server returns 401, UI shows error message
"""

import pytest
import requests
from uuid import uuid4
from playwright.sync_api import Page


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _unique(prefix: str) -> str:
    return f"{prefix}_{str(uuid4())[:8]}"


def _register_via_api(base_url: str, user_data: dict) -> None:
    resp = requests.post(f"{base_url}/auth/register", json=user_data)
    assert resp.status_code == 201, f"Setup registration failed: {resp.text}"


# ---------------------------------------------------------------------------
# Positive Tests
# ---------------------------------------------------------------------------

@pytest.mark.e2e
def test_register_valid_data_shows_success(page: Page, fastapi_server: str):
    """Register with valid data and confirm the success message appears."""
    base_url = fastapi_server.rstrip("/")
    username = _unique("user")
    email = f"{username}@example.com"

    page.goto(f"{base_url}/register")

    page.fill("#username", username)
    page.fill("#email", email)
    page.fill("#first_name", "Test")
    page.fill("#last_name", "User")
    page.fill("#password", "SecurePass123!")
    page.fill("#confirm_password", "SecurePass123!")

    page.click("button[type='submit']")

    # Wait for success banner
    page.wait_for_selector("#successAlert:not(.hidden)", timeout=5000)
    success_text = page.inner_text("#successMessage")
    assert "successful" in success_text.lower(), (
        f"Expected success message, got: {success_text!r}"
    )


@pytest.mark.e2e
def test_login_valid_credentials_shows_success(page: Page, fastapi_server: str):
    """Login with correct credentials and confirm success message / token stored."""
    base_url = fastapi_server.rstrip("/")
    username = _unique("loginuser")
    email = f"{username}@example.com"

    user_data = {
        "first_name": "Login",
        "last_name": "Test",
        "email": email,
        "username": username,
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    _register_via_api(base_url, user_data)

    page.goto(f"{base_url}/login")
    page.fill("#email", email)
    page.fill("#password", "SecurePass123!")
    page.click("button[type='submit']")

    # Success banner appears before the redirect
    page.wait_for_selector("#successAlert:not(.hidden)", timeout=5000)
    success_text = page.inner_text("#successMessage")
    assert len(success_text) > 0, "Expected a non-empty success message"

    # Verify the JWT was stored in localStorage
    access_token = page.evaluate("() => localStorage.getItem('access_token')")
    assert access_token and len(access_token) > 0, "Expected access_token in localStorage"


# ---------------------------------------------------------------------------
# Negative Tests
# ---------------------------------------------------------------------------

@pytest.mark.e2e
def test_register_short_password_shows_error(page: Page, fastapi_server: str):
    """Short password triggers client-side error before hitting the server."""
    base_url = fastapi_server.rstrip("/")

    page.goto(f"{base_url}/register")
    page.fill("#username", "someuser123")
    page.fill("#email", "someuser@example.com")
    page.fill("#first_name", "Some")
    page.fill("#last_name", "User")
    page.fill("#password", "short")          # too short, no special chars
    page.fill("#confirm_password", "short")
    page.click("button[type='submit']")

    # Client-side validation should surface an error without a server round-trip
    page.wait_for_selector("#errorAlert:not(.hidden)", timeout=3000)
    error_text = page.inner_text("#errorMessage")
    assert "password" in error_text.lower(), (
        f"Expected password-related error, got: {error_text!r}"
    )

    # Success banner must NOT be visible
    success_hidden = page.evaluate(
        "() => document.getElementById('successAlert').classList.contains('hidden')"
    )
    assert success_hidden, "Success alert should remain hidden on invalid input"


@pytest.mark.e2e
def test_login_wrong_password_shows_error(page: Page, fastapi_server: str):
    """Login with wrong password -> server returns 401, UI displays error."""
    base_url = fastapi_server.rstrip("/")
    username = _unique("badpass")
    email = f"{username}@example.com"

    user_data = {
        "first_name": "Bad",
        "last_name": "Pass",
        "email": email,
        "username": username,
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    _register_via_api(base_url, user_data)

    page.goto(f"{base_url}/login")
    page.fill("#email", email)
    page.fill("#password", "WrongPassword123!")   # deliberately wrong
    page.click("button[type='submit']")

    # Error banner should appear after the server rejects the credentials
    page.wait_for_selector("#errorAlert:not(.hidden)", timeout=5000)
    error_text = page.inner_text("#errorMessage")
    assert len(error_text) > 0, "Expected a non-empty error message on bad credentials"

    # Success banner must NOT be visible
    success_hidden = page.evaluate(
        "() => document.getElementById('successAlert').classList.contains('hidden')"
    )
    assert success_hidden, "Success alert should not appear on failed login"
