"""Offline tests of sign-in with a fake Neon Auth. No account is created."""
import pytest

from manager import auth


class Response:
    def __init__(self, status, data):
        self.status_code, self._data = status, data
        self.ok = status < 400

    def json(self):
        return self._data


class FakeNeonAuth:
    """Stands in for requests.Session and the service behind it (test data)."""

    def __init__(self):
        self.headers, self.cookies, self.users = {}, {}, {}

    def request(self, method, url, json=None, timeout=None):
        path = url.split("/auth", 1)[1]
        if path == "/sign-up/email":
            if json["email"] in self.users:
                return Response(422, {"message": "User already exists"})
            self.users[json["email"]] = json
            self.cookies["session"] = json["email"]
        elif path == "/sign-in/email":
            user = self.users.get(json["email"])
            if not user or user["password"] != json["password"]:
                return Response(401, {"message": "Invalid email or password"})
            self.cookies["session"] = json["email"]
        elif path == "/sign-out":
            self.cookies.clear()
        elif path == "/get-session":
            email = self.cookies.get("session")
            if not email:
                return Response(200, None)
            return Response(200, {"user": {"id": "test-id", "name": self.users[email]["name"], "email": email}})
        return Response(200, {})


def client(fake):
    return auth.AuthClient("https://example.test/db/auth", fake)


PASSWORD = "test-data-password"


def test_sign_up_sign_out_sign_in():
    c = client(FakeNeonAuth())
    assert c.sign_up("Test data", "a@example.test", PASSWORD).email == "a@example.test"
    c.sign_out()
    assert c.current_user() is None
    assert c.sign_in("a@example.test", PASSWORD).name == "Test data"


def test_wrong_password_and_duplicate_are_refused():
    fake = FakeNeonAuth()
    client(fake).sign_up("Test data", "a@example.test", PASSWORD)
    fake.cookies.clear()
    with pytest.raises(auth.AuthError, match="Invalid email or password"):
        client(fake).sign_in("a@example.test", "wrong-test-data")
    with pytest.raises(auth.AuthError, match="already exists"):
        client(fake).sign_up("Test data", "a@example.test", PASSWORD)
    assert client(fake).current_user() is None


def test_short_password_never_reaches_the_service():
    fake = FakeNeonAuth()
    with pytest.raises(auth.AuthError, match="at least 8"):
        client(fake).sign_up("Test data", "a@example.test", "short")
    assert not fake.users


def test_server_errors_are_not_shown_verbatim():
    class Broken(FakeNeonAuth):
        def request(self, *args, **kwargs):
            return Response(500, {"message": "internal detail"})

    with pytest.raises(auth.AuthError) as error:
        client(Broken()).current_user()
    assert "internal detail" not in str(error.value)
