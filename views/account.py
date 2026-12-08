"""The account page: sign in with Google, then see saved conversations grouped
into projects, open them again, and delete anything."""

import html
from datetime import datetime

import requests
import streamlit as st

import accounts
from ui import footer, log_error

st.markdown("""
<style>
.block-container { max-width: 900px; }
.acct-head h1 { font-family: var(--display); font-size: 2.4rem; margin: 1.5rem 0 .3rem; }
.acct-head p { color: var(--muted); margin: 0 0 1.2rem; }
.acct-list { color: var(--soft); line-height: 1.7; }
.conv-title { font-weight: 500; color: var(--text); }
.conv-meta { font-size: .8rem; color: var(--muted); }
.group-name { font-family: var(--display); font-size: 1.3rem; color: var(--text); margin: .2rem 0 .4rem; }
</style>
""", unsafe_allow_html=True)


def when(stamp):
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).astimezone().strftime("%b %-d, %Y")
    except ValueError:
        return ""


# ---- Signed out: the sign-in page -----------------------------------------------
if not accounts.signed_in():
    st.markdown('<div class="acct-head"><h1>Save your conversations</h1>'
                '<p>Sign in to keep your conversations, come back to them later, and group them into projects, '
                'like one for your apartment and one for your job.</p></div>', unsafe_allow_html=True)
    if accounts.available():
        if st.button("Sign in with Google", type="primary", icon=":material/login:"):
            accounts.sign_in()
        if accounts.dev_login():
            st.caption("Test mode on this computer: this signs in to a local test account, not Google.")
    else:
        st.info("Accounts aren't switched on yet. You can still use the assistant without signing in.")
    st.markdown(
        '<div class="acct-list">'
        "<b>Signing in is optional.</b> The assistant works the same without an account.<br>"
        "<b>What's saved:</b> your messages, the answers, and the files you attach, so you can reopen them.<br>"
        "<b>Only you can see them.</b> The Bridge uses Google only to know it's you; it never sees your password.<br>"
        "<b>Delete anytime:</b> one conversation, a project, or everything, from this page.<br>"
        '<a href="how-it-works#privacy" target="_self">More about your privacy</a></div>',
        unsafe_allow_html=True)
    footer()
    st.stop()

# ---- Signed in -----------------------------------------------------------------------
user = accounts.current_user()
store = accounts.store()
head, out = st.columns([4, 1], vertical_alignment="bottom")
head.markdown(f'<div class="acct-head"><h1>Your conversations</h1><p>Signed in as '
              f'{html.escape(user["name"] or user["email"])}</p></div>', unsafe_allow_html=True)
if out.button("Sign out", icon=":material/logout:", use_container_width=True):
    accounts.sign_out()

if store is None:
    st.warning("Saving isn't set up yet (no database), so conversations can't be saved for now.")
    footer()
    st.stop()

try:
    projects = store.projects(user["id"])
    conversations = store.conversations(user["id"])
except (requests.RequestException, OSError, ValueError) as e:
    log_error("account page", e)
    st.error("Your saved conversations couldn't be loaded just now. Please try again in a minute.")
    footer()
    st.stop()

top_new, top_project = st.columns([1, 1.4], vertical_alignment="bottom")
if top_new.button("New conversation", icon=":material/add:", type="primary", use_container_width=True):
    for key in ("messages", "conversation_id", "project_id", "province", "checks", "cite_checks", "waiting", "lawyer_pdf"):
        st.session_state.pop(key, None)
    st.switch_page("views/assistant.py")
with top_project.form("new-project", border=False, clear_on_submit=True):
    name_col, add_col = st.columns([3, 1.3], vertical_alignment="bottom")
    name = name_col.text_input("New project", placeholder="New project, e.g. My apartment", max_chars=60,
                               label_visibility="collapsed")
    if add_col.form_submit_button("Add project", use_container_width=True) and name.strip():
        store.add_project(user["id"], name.strip())
        st.rerun()

project_names = {p["id"]: p["name"] for p in projects}


def conversation_row(c, project_id):
    title, open_col, menu_col = st.columns([6, 1.2, 0.6], vertical_alignment="center")
    title.markdown(f'<div class="conv-title">{html.escape(c["title"] or "Conversation")}</div>'
                   f'<div class="conv-meta">{when(c["updated_at"])}</div>', unsafe_allow_html=True)
    if open_col.button("Open", key=f"open-{c['id']}", use_container_width=True):
        if accounts.open_conversation(c["id"]):
            st.switch_page("views/assistant.py")
        st.error("That conversation couldn't be found.")
    with menu_col.popover("", icon=":material/more_vert:", use_container_width=True):
        options = {"none": "No project", **project_names}
        move = st.selectbox("Move to project", list(options), format_func=options.get,
                            index=list(options).index(project_id or "none"), key=f"move-{c['id']}")
        if move != (project_id or "none"):
            store.move_conversation(user["id"], c["id"], None if move == "none" else move)
            st.rerun()
        if st.button("Delete this conversation", key=f"del-{c['id']}", icon=":material/delete:"):
            store.delete_conversation(user["id"], c["id"])
            if st.session_state.get("conversation_id") == c["id"]:
                st.session_state.pop("conversation_id", None)
            st.rerun()


groups = [(p["id"], p["name"]) for p in projects] + [(None, "Not in a project")]
if not conversations and not projects:
    st.info("Nothing saved yet. Start a conversation while signed in and it's saved automatically.")
for project_id, label in groups:
    mine = [c for c in conversations if (c.get("project_id") or None) == project_id]
    if project_id is None and not mine:
        continue
    with st.container(border=True, key=f"group-{project_id or 'none'}"):
        name_col, edit_col = st.columns([6, 1], vertical_alignment="center")
        name_col.markdown(f'<div class="group-name">{html.escape(label)}</div>', unsafe_allow_html=True)
        if project_id:
            with edit_col.popover("", icon=":material/edit:", use_container_width=True):
                new_name = st.text_input("Project name", value=label, key=f"rename-{project_id}", max_chars=60)
                if st.button("Rename", key=f"rename-btn-{project_id}") and new_name.strip():
                    store.rename_project(user["id"], project_id, new_name.strip())
                    st.rerun()
                st.caption("Deleting a project keeps its conversations; they move to Not in a project.")
                if st.button("Delete project", key=f"delproj-{project_id}", icon=":material/delete:"):
                    store.delete_project(user["id"], project_id)
                    st.rerun()
        if not mine:
            st.caption("No conversations here yet. Use the project menu in a conversation to add one.")
        for c in mine:
            conversation_row(c, project_id)

with st.expander("Delete all my data"):
    st.markdown("This permanently deletes every saved conversation, project and file in your account. "
                "It can't be undone.")
    sure = st.checkbox("I understand, delete everything")
    if st.button("Delete everything", type="primary", disabled=not sure, icon=":material/delete_forever:"):
        store.delete_everything(user["id"])
        for key in ("messages", "conversation_id", "project_id"):
            st.session_state.pop(key, None)
        st.success("Everything in your account was deleted.")
        st.rerun()

footer()
