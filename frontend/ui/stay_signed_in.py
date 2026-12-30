"""Stay signed in after a reload, with a cookie that scripts on the page cannot read.

Streamlit cannot set such a cookie itself, so server.py adds the route below. The page never gets
the token: it sends a code that works once, and the route answers with the cookie. If the app runs
without server.py, the request fails silently and a reload asks the user to sign in, as before.
"""
from __future__ import annotations

import secrets
import time
from typing import Dict, Optional, Tuple

import streamlit as st
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

COOKIE = "manager_session"
PATH = "/stay-signed-in"
MAX_AGE = 7 * 24 * 3600  # seconds; the sign-in service can end the session earlier
CODE_AGE = 60  # seconds
MAX_COOKIE = 3800  # characters; browsers drop a cookie of more than 4096 bytes
HEADER = "x-manager"  # another site cannot send it, so it cannot sign a visitor in or out

_codes: Dict[str, Tuple[str, float]] = {}  # code -> (token, when it ends); shared by all users of this process


def saved_token() -> Optional[str]:
    """The token of this browser, unless the user signed out since the page was opened."""
    return None if st.session_state.get("signed_out") else st.context.cookies.get(COOKIE)


def remember(token: str) -> None:
    st.session_state.pop("signed_out", None)
    st.session_state.cookie_job = token


def forget() -> None:
    """Call after session_state.clear(). The page keeps the old cookie until it is reloaded."""
    st.session_state.signed_out = True
    st.session_state.cookie_job = ""


def update_cookie() -> None:
    """At the end of a run, when the page is drawn: set or delete the cookie if something changed."""
    token = st.session_state.pop("cookie_job", None)
    if token is None:
        return
    options = f'method: "POST", body: "{_new_code(token)}"' if token else 'method: "DELETE"'
    st.html(f'<script>fetch("{PATH}", {{{options}, headers: {{"{HEADER}": "1"}}}}).catch(() => {{}});</script>',
            unsafe_allow_javascript=True)


def _new_code(token: str) -> str:
    now = time.monotonic()
    for code in [code for code, (_, end) in list(_codes.items()) if end < now]:
        _codes.pop(code, None)
    code = secrets.token_urlsafe(32)
    _codes[code] = token, now + CODE_AGE
    return code


async def _route(request: Request) -> Response:
    if HEADER not in request.headers:
        return Response(status_code=403)
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    flags = {"httponly": True, "secure": https, "samesite": "lax", "path": "/"}
    if request.method == "DELETE":
        response.delete_cookie(COOKIE, **flags)
        return response
    code = (await request.body())[:100].decode("ascii", "ignore")
    token, end = _codes.pop(code, ("", 0.0))
    if end < time.monotonic() or len(token) > MAX_COOKIE:
        return Response(status_code=400)
    response.set_cookie(COOKIE, token, max_age=MAX_AGE, **flags)
    return response


ROUTES = [Route(PATH, _route, methods=["POST", "DELETE"])]
