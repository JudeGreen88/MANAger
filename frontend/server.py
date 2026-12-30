"""Starts the frontend: app.py, plus the route that keeps users signed in (ui/stay_signed_in.py).

    streamlit run server.py      (from frontend/)
"""
import streamlit as st

from ui.stay_signed_in import ROUTES

app = st.App("app.py", routes=ROUTES)
