"""Developer status page for the Neon services. Not part of the product UI.

Run locally only (each check writes to the database and bucket):
    streamlit run neon_status.py
"""
import streamlit as st

from manager.neon_services import load_env, run_checks

st.set_page_config(page_title="MANAger: Neon status (test data)")
load_env()

st.title("Neon service status")
st.write("Developer page. Every row and file these checks write is test data.")

if st.button("Run service checks"):
    with st.spinner("Checking services"):
        results = run_checks()
    failed = sum(not r.ok for r in results)
    if failed:
        st.error(f"{failed} of {len(results)} checks failed.")
    else:
        st.success(f"All {len(results)} checks passed.")
    for r in results:
        # The result is written as a word, so colour is not the only signal.
        st.markdown(f"**{r.service}: {'Passed' if r.ok else 'Failed'}**")
        st.text(r.detail)

st.caption("Realtime is checked from the terminal: python -m scripts.neon_smoke")
