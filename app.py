"""The Bridge website: a home page, the chat assistant, and a
"How it works" page, with navigation along the top.

    .venv/bin/streamlit run app.py
"""

import quiet  # noqa: F401  (must come before the AI libraries)

import os
import sys
from pathlib import Path

import streamlit as st


def compiled_time(module):
    """The file's modification time when Python compiled it (recorded in its
    __pycache__ copy), or None if there's no usable copy."""
    try:
        header = Path(module.__cached__).read_bytes()[:16]
        if int.from_bytes(header[4:8], "little") != 0:  # compiled copy without a time stamp
            return None
        return int.from_bytes(header[8:12], "little")
    except (AttributeError, OSError, TypeError):
        return None


def reload_changed_files():
    """Load this project's files fresh if any changed since they were loaded.

    Streamlit re-reads app.py and the pages on every visit, but keeps the
    other project files (get_laws.py, search.py, ...) it already loaded. After
    an update, the old copies would stay in use until the app is restarted.
    If any project file changed, all of them are dropped so they load again
    together (so they never mix old and new versions).
    """
    root = Path(__file__).parent
    seen = quiet.__dict__.setdefault("_file_times", {})  # survives between visits
    fresh = quiet.__dict__.pop("_just_reloaded", False)
    ours = {name: module for name, module in list(sys.modules.items())
            if getattr(module, "__file__", None) and Path(module.__file__).parent == root
            and name not in ("quiet", "__main__")}
    changed = False
    for name, module in ours.items():
        try:
            now = int(Path(module.__file__).stat().st_mtime) & 0xFFFFFFFF
        except OSError:
            continue
        if name not in seen:
            # First time we see it: right after a reload it's the current file;
            # otherwise use the time it was compiled (it may have been loaded
            # before an update).
            seen[name] = now if fresh else (compiled_time(module) or now)
        changed = changed or seen[name] != now
    if changed:
        for name in ours:
            del sys.modules[name]
        seen.clear()
        quiet._just_reloaded = True


reload_changed_files()

from search import build, get_collection  # noqa: E402
from accounts import available as accounts_available, signed_in  # noqa: E402
from ui import apply_style  # noqa: E402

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
def ensure_database(data_version=None):
    """Build the search database when it's missing or out of date.

    data_version (the law and policy files' sizes and dates) makes this run
    again whenever the laws or company policies change, instead of reusing the
    first result. The policy search is rebuilt whenever its size doesn't match
    the saved policies, so new companies show up after an update.

    The database (db/) isn't uploaded to GitHub, because it's too big. It's
    rebuilt here from the law chunks (data/chunks/, one file per province) and the saved search
    numbers (vectors/), which takes seconds.
    """
    import shutil
    import policies
    from chromadb.api.client import SharedSystemClient
    from make_chunks import load_chunks
    from search import DB_DIR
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
    if count != len(load_chunks()):
        with st.spinner("Getting the law search ready..."):
            build()
    if policies.get_collection().count() != policies.section_count():
        with st.spinner("Getting the policy search ready..."):
            policies.build_index()


load_api_key()
from make_chunks import chunks_version  # noqa: E402
from policies import policies_version  # noqa: E402
ensure_database((chunks_version(), policies_version()))
apply_style()
st.logo("static/logo.svg", size="large", link="https://ontario-law-ai-hairmdjbph7rmavchjbpbd.streamlit.app/")

pages = st.navigation(
    [
        st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("views/assistant.py", title="Assistant", icon=":material/forum:", url_path="assistant"),
        st.Page("views/resolution.py", title="Consumer Resolution", icon=":material/handshake:",
                url_path="consumer-resolution"),
        st.Page("views/community.py", title="Community", icon=":material/groups:", url_path="community"),
        st.Page("views/how_it_works.py", title="How it works", icon=":material/menu_book:",
                url_path="how-it-works"),
    ] + ([  # only once accounts are switched on (see docs/ACCOUNTS_SETUP.md)
        st.Page("views/account.py", title="My conversations" if signed_in() else "Sign in",
                icon=":material/folder_open:" if signed_in() else ":material/login:", url_path="account"),
    ] if accounts_available() else []),
    position="top",
)
# The "Ask a question" button on the right of the top bar (not needed on the chat page itself).
if pages.url_path != "assistant":
    st.markdown('<a class="nav-cta" href="assistant" target="_self">Open the assistant</a>', unsafe_allow_html=True)
pages.run()
