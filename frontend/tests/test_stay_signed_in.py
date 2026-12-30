"""Checked items and the sign-in stay after a reload of the page. Offline, with test data."""
import re

import pytest
import requests
from starlette.applications import Starlette
from starlette.testclient import TestClient

from tests.test_app_flow import COMPLETE, APP, AppTest, backend, click, create_account, start  # noqa: F401
import api
from ui import stay_signed_in

HEADERS = {stay_signed_in.HEADER: "1"}


@pytest.fixture
def browser(backend, monkeypatch):  # noqa: F811
    """The cookies of one browser. AppTest has no real cookies and runs no scripts, so `finish` stands in for the page."""
    page = TestClient(Starlette(routes=stay_signed_in.ROUTES), base_url="https://testserver")
    monkeypatch.setattr(
        stay_signed_in, "saved_token",
        lambda: None if stay_signed_in.st.session_state.get("signed_out") else page.cookies.get(stay_signed_in.COOKIE))
    return page


def finish(app, page):
    """Do what the script at the end of the page does. Returns the answer of the route."""
    script = next(e.proto.body for e in app.get("html") if stay_signed_in.PATH in e.proto.body)
    code = re.search(r'body: "([^"]+)"', script)
    if code:
        return page.post(stay_signed_in.PATH, content=code.group(1), headers=HEADERS)
    return page.delete(stay_signed_in.PATH, headers=HEADERS)


def signed_in(page):
    app = create_account(start())
    assert finish(app, page).status_code == 204
    return app


def test_a_reload_keeps_the_user_signed_in_and_sign_out_ends_it(browser):
    signed_in(browser)
    reloaded = start()
    assert reloaded.text[0].value == "Signed in as Test data (a@example.test)"
    click(reloaded, "Sign out")
    assert "user" not in reloaded.session_state
    assert finish(reloaded, browser).status_code == 204
    assert stay_signed_in.COOKIE not in browser.cookies
    assert "user" not in start().session_state


def test_a_session_that_ended_asks_to_sign_in(browser):
    browser.post(stay_signed_in.PATH, content=stay_signed_in._new_code("not-a-token"), headers=HEADERS)
    assert stay_signed_in.COOKIE in browser.cookies
    app = start()
    assert "user" not in app.session_state and not app.exception
    finish(app, browser)
    assert stay_signed_in.COOKIE not in browser.cookies


def test_the_cookie_survives_when_the_backend_is_down(browser, monkeypatch):
    signed_in(browser)

    def down(*args, **kwargs):
        raise requests.ConnectionError
    with monkeypatch.context() as patch:
        patch.setattr(requests, "request", down)
        app = start()
        assert app.error and not app.exception
        assert not any(stay_signed_in.PATH in e.proto.body for e in app.get("html"))
    assert "user" in start().session_state


def test_the_cookie_is_protected_and_the_code_works_once(browser):
    app = create_account(start())
    token = app.session_state["token"]
    assert all(token not in e.proto.body for e in app.get("html"))
    script = next(e.proto.body for e in app.get("html") if stay_signed_in.PATH in e.proto.body)
    code = re.search(r'body: "([^"]+)"', script).group(1)
    assert browser.post(stay_signed_in.PATH, content=code).status_code == 403  # what another site could send
    cookie = browser.post(stay_signed_in.PATH, content=code, headers=HEADERS).headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
    assert browser.post(stay_signed_in.PATH, content=code, headers=HEADERS).status_code == 400


def test_an_old_code_is_refused(browser, monkeypatch):
    monkeypatch.setattr(stay_signed_in, "CODE_AGE", -1)
    assert finish(create_account(start()), browser).status_code == 400
    assert stay_signed_in.COOKIE not in browser.cookies


def boxes(app):
    return {box.key: box.value for box in app.checkbox if box.key and box.key.startswith("buy_")}


def test_checked_items_stay_after_a_reload(backend, browser):  # noqa: F811
    backend[1]["test-id"] = COMPLETE
    app = signed_in(browser)
    first, second = list(boxes(app))[:2]
    app.checkbox(key=first).check().run()
    app.checkbox(key=second).check().run()
    app.checkbox(key=first).uncheck().run()
    assert [key for key, checked in boxes(start()).items() if checked] == [second]


def test_a_new_week_starts_with_an_empty_list(backend, browser):  # noqa: F811
    backend[1]["test-id"] = COMPLETE
    app = signed_in(browser)
    app.checkbox(key=next(iter(boxes(app)))).check().run()
    app.button(key="next-week").click().run()
    app.button(key="build-next-week").click().run()
    assert not any(boxes(app).values()) and not any(boxes(start()).values())


def test_a_swap_keeps_only_the_checks_whose_amount_did_not_change(backend, browser):  # noqa: F811
    backend[1]["test-id"] = COMPLETE
    app = signed_in(browser)
    for key in boxes(app):
        app.checkbox(key=key).check().run()
    click(app, "Swap Monday dinner")
    next(b for b in app.button if b.key and b.key.startswith("choose_")).click().run()
    after = boxes(app)
    assert any(after.values()) and not all(after.values())
    assert boxes(start()) == after


def test_a_check_that_was_not_saved_says_so_and_is_saved_with_the_next_one(backend, browser, monkeypatch):  # noqa: F811
    backend[1]["test-id"] = COMPLETE
    app = signed_in(browser)
    first, second = list(boxes(app))[:2]

    def down(*args, **kwargs):
        raise requests.ConnectionError
    with monkeypatch.context() as patch:
        patch.setattr(requests, "request", down)
        app.checkbox(key=first).check().run()
    assert "was not saved" in app.error[0].value and boxes(app)[first]
    app.checkbox(key=second).check().run()
    assert not app.error
    assert [key for key, checked in boxes(start()).items() if checked] == [first, second]


def save_same_answers(client, app):
    headers = {"Authorization": f"Bearer {app.session_state['token']}"}
    answers = client.get("/profile", headers=headers).json()["profile"]
    assert client.put("/profile", json=answers, headers=headers).status_code == 200


def test_saving_the_same_answers_keeps_the_checks(backend, browser):  # noqa: F811
    client, db = backend
    db["test-id"] = api._choose_week(COMPLETE)
    app = signed_in(browser)
    app.checkbox(key=next(iter(boxes(app)))).check().run()
    checked = db["test-id"].checked
    save_same_answers(client, app)
    assert checked and db["test-id"].checked == checked


def test_the_same_answers_with_another_week_start_an_empty_list(backend, browser):  # noqa: F811
    client, db = backend
    db["test-id"] = COMPLETE  # a week of before 2026-12-30: saving the answers gives a varied one
    app = signed_in(browser)
    for key in boxes(app):
        app.checkbox(key=key).check().run()
    assert all(boxes(app).values())
    save_same_answers(client, app)
    assert db["test-id"].week and db["test-id"].checked == {}
    assert not any(boxes(start()).values())
