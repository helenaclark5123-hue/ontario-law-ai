"""The "Consumer Resolution" link in the top bar: turns the Consumer Resolution
Bot on and opens the chat page."""

import streamlit as st

st.session_state["karen"] = True
st.switch_page("views/assistant.py")
