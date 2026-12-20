"""MANAger frontend: sign-in, then the questionnaire and saved profile.

    streamlit run app.py      (from frontend/, with the backend running)
"""
import streamlit as st

import api_client as api
from ui import plan_ui, profile_ui


def sign_in_screen(min_password: int) -> None:
    notice = st.session_state.pop("notice", None)
    if notice:
        st.error(f"Error: {notice}")
    choice = st.radio("Account", ["Sign in", "Create account"], horizontal=True)
    creating = choice == "Create account"
    with st.form("create" if creating else "signin"):
        st.subheader(choice)
        name = st.text_input("Name", autocomplete="name") if creating else ""
        email = st.text_input("Email", autocomplete="email")
        password = st.text_input(
            "Password",
            type="password",
            autocomplete="new-password" if creating else "current-password",
            help=f"At least {min_password} characters." if creating else None,
        )
        submitted = st.form_submit_button(choice)
    if not submitted:
        return
    body = {"email": email, "password": password}
    try:
        if creating:
            session = api.call("POST", "/auth/sign-up", body={"name": name, **body})
        else:
            session = api.call("POST", "/auth/sign-in", body=body)
    except api.ApiError as error:
        st.error(f"Error: {error}")
        return
    st.session_state.token = session["token"]
    st.session_state.user = session["user"]
    st.rerun()


def signed_in_screen(options: dict) -> None:
    user, token = st.session_state.user, st.session_state.token
    st.text(f"Signed in as {user['name']} ({user['email']})")
    if st.button("Sign out"):
        try:
            api.call("POST", "/auth/sign-out", token)
        except api.SessionExpired:
            pass  # already signed out
        except api.ApiError as error:
            st.error(f"Error: {error}")
            return
        st.session_state.clear()  # nothing of this user stays for the next one
        st.rerun()
    if "saved" not in st.session_state:
        try:
            st.session_state.saved = api.call("GET", "/profile", token)
        except api.SessionExpired:
            raise
        except api.ApiError:
            st.error("Error: could not load your profile. Reload the page to try again.")
            return
    saved = st.session_state.saved
    if saved["summary"] is None or st.session_state.get("editing"):
        profile_ui.questionnaire(token, saved["profile"], options)
    else:
        profile_ui.summary(token, saved, options)
        plan_ui.weekly_plan_screen(token)


st.set_page_config(page_title="MANAger")
st.title("MANAger")
try:
    if "options" not in st.session_state:
        st.session_state.options = api.call("GET", "/options")
    if "user" in st.session_state:
        signed_in_screen(st.session_state.options)
    else:
        sign_in_screen(st.session_state.options["min_password"])
except api.SessionExpired as error:
    st.session_state.clear()
    st.session_state.notice = str(error)
    st.rerun()
except api.ApiError as error:
    st.error(f"Error: {error}")
