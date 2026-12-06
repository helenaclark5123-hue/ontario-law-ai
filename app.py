"""The Bridge website: a home page, the chat assistant, and a
"How it works" page, with navigation along the top.

    .venv/bin/streamlit run app.py
"""

import quiet  # noqa: F401  (must come before the AI libraries)

import os

import streamlit as st

from search import build, get_collection
from ui import apply_style

st.set_page_config(page_title="The Bridge: Your rights, in plain words", page_icon=":material/balance:",
                   layout="wide")


def load_api_key():
    """Online, the key comes from Streamlit secrets; on my computer, from .env.

    Streamlit secrets are set in the app's settings on Streamlit Community
    Cloud, so the key never has to be in the code or uploaded to GitHub.
    If there are no secrets (on my computer), answer.py reads .env instead.
    """
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # no secrets file exists on my computer
        key = None
    if key:
        os.environ["ANTHROPIC_API_KEY"] = key


@st.cache_resource(show_spinner=False)
def ensure_database():
    """Build the search database when it's missing or out of date.

    The database (db/) isn't uploaded to GitHub, because it's too big. It's
    rebuilt here from the law chunks (data/chunks.json) and the saved search
    numbers (vectors/), which takes seconds.
    """
    import json
    import shutil
    import policies
    from chromadb.api.client import SharedSystemClient
    from search import CHUNKS_FILE, DB_DIR
    try:
        count = get_collection().count()
        policies.get_collection().count()
    except Exception:
        # The database files are damaged or were removed while the app was
        # running (for example when an update deletes the old db/). Start over:
        # it's rebuilt from vectors/ below.
        SharedSystemClient.clear_system_cache()
        shutil.rmtree(DB_DIR, ignore_errors=True)
        count = -1
    if count != len(json.loads(CHUNKS_FILE.read_text())):
        with st.spinner("Getting the law search ready..."):
            build()
    if policies.get_collection().count() == 0:
        with st.spinner("Getting the policy search ready..."):
            policies.build_index()


load_api_key()
ensure_database()
apply_style()
st.logo("static/logo.svg", size="large", link="https://ontario-law-ai-hairmdjbph7rmavchjbpbd.streamlit.app/")

pages = st.navigation(
    [
        st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("views/assistant.py", title="Assistant", icon=":material/forum:", url_path="assistant"),
        st.Page("views/how_it_works.py", title="How it works", icon=":material/menu_book:",
                url_path="how-it-works"),
    ],
    position="top",
)
pages.run()
