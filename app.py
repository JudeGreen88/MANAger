"""MANAger app entry point: sign-in, then the questionnaire and saved profile.

    streamlit run app.py
"""
import streamlit as st

from manager import plan_ui, profile_store, profile_ui
from manager.auth import MIN_PASSWORD, AuthClient, AuthError
from manager.neon_services import load_env


def sign_in_screen() -> None:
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
            help=f"At least {MIN_PASSWORD} characters." if creating else None,
        )
        submitted = st.form_submit_button(choice)
    if not submitted:
        return
    try:
        client = AuthClient()
        user = (
            client.sign_up(name, email, password)
            if creating
            else client.sign_in(email, password)
        )
    except AuthError as error:
        st.error(f"Error: {error}")
        return
    st.session_state.auth_client = client
    st.session_state.user = user
    st.rerun()


def signed_in_screen() -> None:
    user = st.session_state.user
    st.text(f"Signed in as {user.name} ({user.email})")
    if st.button("Sign out"):
        try:
            st.session_state.auth_client.sign_out()
        except AuthError as error:
            st.error(f"Error: {error}")
            return
        st.session_state.clear()  # nothing of this user stays for the next one
        st.rerun()
    if "profile" not in st.session_state:
        try:
            st.session_state.profile = profile_store.load_profile(user.id)
        except Exception:  # never show database details to the user
            st.error("Error: could not load your profile. Reload the page to try again.")
            return
    profile = st.session_state.profile
    if profile is None or st.session_state.get("editing"):
        profile_ui.questionnaire(user.id, profile)
    else:
        profile_ui.summary(user.id, profile)
        plan_ui.weekly_plan_screen(profile)


st.set_page_config(page_title="MANAger")
load_env()
st.title("MANAger")
if "user" in st.session_state:
    signed_in_screen()
else:
    sign_in_screen()
