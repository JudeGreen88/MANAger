"""ManaGer frontend. Run `streamlit run server.py` from frontend/, with the API running."""
import streamlit as st

import api_client as api
from ui import plan_ui, profile_ui, public_ui, statement_ui, stay_signed_in, theme
from ui.i18n import api_error, language, tr
from ui.shopping_ui import shopping_screen


def sign_in_screen(min_password: int, *, start_create: bool = False) -> None:
    with st.container(key="signin-layout"):
        pitch, account = st.columns([1.35, 1], gap="medium", vertical_alignment="center")
        with pitch:
            theme.hero(
                tr("Meal planning in Jerusalem", "תכנון ארוחות בירושלים"),
                tr("Plan your meals. Know your grocery budget.", "מתכננים ארוחות. יודעים כמה יעלו הקניות."),
                tr("Build a weekly plan around your preferences, then compare grocery baskets.",
                   "בונים תפריט שבועי לפי ההעדפות ומשווים את סל הקניות בין הרשתות."),
            )
        with account, st.container(key="account-panel"):
            notice = st.session_state.pop("notice", None)
            if notice:
                st.error(api_error(notice))
            sign_in = tr("Sign in", "התחברות")
            sign_up = tr("Create account", "יצירת חשבון")
            choice = st.radio(
                tr("Account", "חשבון"), ["Sign in", "Create account"], horizontal=True,
                format_func=lambda value: sign_up if value == "Create account" else sign_in,
                index=int(start_create), label_visibility="collapsed", key="account_mode",
            )
            creating = choice == "Create account"
            with st.form("create" if creating else "signin"):
                st.subheader(sign_up if creating else sign_in)
                name = st.text_input(tr("Name", "שם"), autocomplete="name") if creating else ""
                email = st.text_input(tr("Email", "דוא״ל"), autocomplete="email")
                password = st.text_input(
                    tr("Password", "סיסמה"), type="password",
                    autocomplete="new-password" if creating else "current-password",
                    help=tr(f"At least {min_password} characters.", f"לפחות {min_password} תווים.") if creating else None,
                )
                submitted = st.form_submit_button(sign_up if creating else sign_in, type="primary")
            st.caption(tr("You stay signed in on this device for up to 7 days. On a shared computer, sign out when you finish.",
                          "החיבור נשמר במכשיר הזה עד 7 ימים. במחשב משותף יש להתנתק בסיום."))
            st.button(tr("Back to home", "חזרה לעמוד הבית"),
                      on_click=public_ui.open_view, args=("home",))
            if not submitted:
                return
            body = {"email": email, "password": password}
            try:
                if creating:
                    session = api.call("POST", "/auth/sign-up", body={"name": name, **body})
                else:
                    session = api.call("POST", "/auth/sign-in", body=body)
            except api.ApiError as error:
                st.error(api_error(str(error)))
                return
            st.session_state.token = session["token"]
            st.session_state.user = session["user"]
            stay_signed_in.remember(session["token"])
            st.rerun()


def signed_in_screen(options: dict) -> None:
    user, token = st.session_state.user, st.session_state.token
    st.title(tr("Your meal planner", "תכנון הארוחות שלי"))
    with st.container(horizontal=True, vertical_alignment="center"):
        st.text(tr(f"Signed in as {user['name']} ({user['email']})",
                   f"מחוברים בתור {user['name']} ({user['email']})"))
        if st.button(tr("Sign out", "התנתקות")):
            try:
                api.call("POST", "/auth/sign-out", token)
            except api.SessionExpired:
                pass
            except api.ApiError as error:
                st.error(api_error(str(error)))
                return
            st.session_state.clear()
            stay_signed_in.forget()
            public_ui.open_view("signin")
            st.rerun()
    if "saved" not in st.session_state:
        try:
            st.session_state.saved = api.call("GET", "/profile", token)
        except api.SessionExpired:
            raise
        except api.ApiError:
            st.error(tr("Error: could not load your profile. Reload the page to try again.",
                        "לא ניתן לטעון את הפרופיל. יש לרענן את הדף ולנסות שוב."))
            return
    saved = st.session_state.saved
    if saved["summary"] is None or st.session_state.get("editing"):
        profile_ui.questionnaire(token, saved["profile"], options)
        return
    shopping_label = tr("Shopping", "קניות")
    tabs_key = f"main_tabs_{language()}"  # the labels, and so the saved choice, depend on the language

    def open_shopping() -> None:
        st.session_state[tabs_key] = shopping_label
        st.session_state.scroll_to_top = True

    week_tab, shopping_tab, profile_tab = st.tabs(
        [tr("Weekly plan", "תפריט שבועי"), shopping_label, tr("Profile", "פרופיל")],
        key=tabs_key, on_change="rerun",
    )
    plan = None
    with week_tab:
        plan = plan_ui.load_plan(token)
        if plan is not None:
            plan_ui.weekly_plan_screen(plan, token, open_shopping)
    with shopping_tab:
        if plan is not None:
            shopping_screen(plan["shopping"], token)
        else:
            st.info(tr("The weekly plan could not be loaded.", "לא ניתן לטעון את התפריט השבועי."))
    with profile_tab:
        profile_ui.summary(token, saved, options)


def restore_session() -> str | None:
    """Sign in again after a reload, with the token this browser kept. Returns an error to show."""
    if "user" in st.session_state or st.query_params.get("view") == statement_ui.VIEW:
        return None
    token = stay_signed_in.saved_token()
    if not token:
        return None
    try:
        st.session_state.user = api.call("GET", "/auth/user", token)
    except api.SessionExpired:
        stay_signed_in.forget()
        return None
    except api.ApiError as error:  # the cookie stays: the next run or reload tries again
        return str(error)
    st.session_state.token = token
    return None


def page_title() -> str:
    if st.query_params.get("view") == statement_ui.VIEW:
        name = statement_ui.title()
    elif "user" in st.session_state:
        name = tr("Your meal planner", "תכנון הארוחות שלי")
    else:
        name = {"signin": tr("Sign in", "התחברות"), "signup": tr("Create account", "יצירת חשבון"),
                "demo": tr("A sample week", "שבוע לדוגמה")}.get(st.query_params.get("view"))
    return f"{name} · ManaGer" if name else "ManaGer"


restore_error = restore_session()
st.set_page_config(page_title=page_title(), page_icon=str(theme.FAVICON), layout="wide")
theme.apply()
theme.masthead()
if restore_error:
    st.error(api_error(restore_error))
try:
    view = st.query_params.get("view", "home")
    signed_in = "user" in st.session_state
    if view == statement_ui.VIEW:
        statement_ui.screen()
    elif signed_in or view in {"signin", "signup"}:
        if "options" not in st.session_state:
            st.session_state.options = api.call("GET", "/options")
        options = st.session_state.options
        if signed_in:
            signed_in_screen(options)
            if st.session_state.pop("scroll_to_top", False):
                theme.scroll_to_top()
            if "focus" in st.session_state:
                theme.focus(st.session_state.pop("focus"))
        else:
            sign_in_screen(options["min_password"], start_create=view == "signup")
    elif view == "demo":
        public_ui.demo()
    else:
        public_ui.home()
except api.SessionExpired as error:
    st.session_state.clear()
    stay_signed_in.forget()
    st.session_state.notice = str(error)
    public_ui.open_view("signin")
    st.rerun()
except api.ApiError as error:
    st.error(api_error(str(error)))
if st.query_params.get("view") != statement_ui.VIEW:
    statement_ui.link()
stay_signed_in.update_cookie()
