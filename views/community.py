"""The Community page: people share their experiences anonymously, and others
read them by area of law. The checking and storage are in community.py."""

import html

import anthropic
import requests
import streamlit as st

import community
from get_laws import PROVINCES
from ui import footer, log_error

st.markdown("""
<style>
.block-container { max-width: 900px; }
.com-head h1 { font-family: var(--display); font-size: 2.6rem; margin: 1.5rem 0 .3rem; }
.com-head p { color: var(--muted); margin: 0 0 1rem; max-width: 640px; }
.story-title { font-family: var(--display); font-size: 1.3rem; color: var(--text); margin: 0 0 .25rem; }
.story-meta { font-size: .8rem; color: var(--muted); margin-bottom: .6rem; }
.story-meta .tag { display: inline-block; padding: .1rem .55rem; border-radius: 999px; border: 1px solid var(--line);
                   margin-right: .35rem; color: var(--soft); }
.story-body { color: var(--soft); line-height: 1.65; white-space: pre-wrap; }
.com-note { font-size: .82rem; color: var(--muted); }
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="com-head"><h1>Community stories</h1>'
    "<p>Real experiences with landlords, jobs, refunds, tickets and more, shared anonymously. "
    "Read what happened to others in your situation, or share your own so the next person knows what to expect.</p></div>",
    unsafe_allow_html=True)

PLACES = {**PROVINCES, "": "Prefer not to say"}

# ---- Share a story ----------------------------------------------------------------
with st.expander("Share your story", icon=":material/edit:", expanded=st.session_state.get("share_open", False)):
    st.markdown(
        '<div class="com-note"><b>Anonymous.</b> No name, account or email is kept with your story, even if you\'re '
        "signed in. Before it's posted, an AI takes out names, businesses, addresses and numbers that could identify "
        "anyone. Only the month and year are shown. Please don't include anything you wouldn't want made public.</div>",
        unsafe_allow_html=True)
    with st.form("share-story", clear_on_submit=False, border=False):
        area_col, place_col = st.columns(2)
        area = area_col.selectbox("Area of law", community.AREAS, index=None, placeholder="Choose one")
        mine = st.session_state.get("province")
        place = place_col.selectbox("Province or territory", list(PLACES), format_func=PLACES.get,
                                    index=list(PLACES).index(mine if mine in PLACES else "ON"))
        title = st.text_input("Title", max_chars=community.MAX_TITLE,
                              placeholder="e.g. Landlord kept my deposit for 'cleaning'")
        story = st.text_area("What happened", max_chars=community.MAX_STORY, height=180,
                             placeholder="What happened, what you did, and how it turned out. What would you tell "
                                         "someone in the same spot?")
        outcome = st.selectbox("How did it turn out?", community.OUTCOMES, index=None, placeholder="Choose one")
        agree = st.checkbox("I understand this will be public, and it describes my own experience.")
        sent = st.form_submit_button("Share anonymously", type="primary", icon=":material/send:")
    if sent:
        st.session_state["share_open"] = True
        if not agree:
            st.warning("Please tick the box to confirm before sharing.")
        else:
            try:
                with st.spinner("Checking your story and making it anonymous..."):
                    community.share(area, place or None, title, story, outcome)
                st.session_state["share_open"] = False
                st.session_state["shared"] = True
                st.rerun()
            except community.PostProblem as e:
                st.warning(str(e))
            except (anthropic.AnthropicError, requests.RequestException, OSError) as e:
                log_error("community share", e)
                st.error("Your story couldn't be shared just now. Please try again in a minute.")
if st.session_state.pop("shared", False):
    st.success("Thank you. Your story is posted anonymously below.")

# ---- Read stories -------------------------------------------------------------------
try:
    posts = community.store().list()
except (requests.RequestException, OSError, ValueError) as e:
    log_error("community list", e)
    posts = None
    st.error("Stories couldn't be loaded just now. Please try again in a minute.")

if posts is not None:
    counts = {a: sum(p.get("area") == a for p in posts) for a in community.AREAS}
    choice = st.pills("Area of law", ["All"] + [a for a in community.AREAS if counts[a]],
                      format_func=lambda a: f"All ({len(posts)})" if a == "All" else f"{a} ({counts[a]})",
                      default="All", key="com-area")
    where_col, sort_col = st.columns(2)
    place_filter = where_col.selectbox("Province or territory", ["all"] + list(PROVINCES),
                                       format_func=lambda c: "Everywhere" if c == "all" else PROVINCES[c])
    order = sort_col.selectbox("Sort by", ["Newest", "Most helpful"])

    shown = [p for p in posts if choice in (None, "All") or p.get("area") == choice]
    if place_filter != "all":
        shown = [p for p in shown if p.get("province") == place_filter]
    if order == "Most helpful":
        shown.sort(key=lambda p: p.get("helpful") or 0, reverse=True)

    if not shown:
        st.info("No stories here yet. Be the first to share one.")
    voted = st.session_state.setdefault("com-voted", set())
    for p in shown:
        with st.container(border=True, key=f"story-{p['id']}"):
            tags = [p.get("area"), PROVINCES.get(p.get("province") or ""), p.get("outcome")]
            meta = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags if t)
            st.markdown(
                f'<div class="story-title">{html.escape(p["title"])}</div>'
                f'<div class="story-meta">{meta} {community.month_year(p["created_at"])}</div>'
                f'<div class="story-body">{html.escape(p["story"])}</div>', unsafe_allow_html=True)
            with st.container(horizontal=True, vertical_alignment="center"):
                helpful = p.get("helpful") or 0
                if st.button(f"Helpful ({helpful})", key=f"help-{p['id']}", type="tertiary",
                             icon=":material/thumb_up:", disabled=("h", p["id"]) in voted):
                    community.store().bump(p["id"], "helpful")
                    voted.add(("h", p["id"]))
                    st.rerun()
                if st.button("Report", key=f"report-{p['id']}", type="tertiary", icon=":material/flag:",
                             disabled=("r", p["id"]) in voted):
                    community.store().bump(p["id"], "reports")
                    voted.add(("r", p["id"]))
                    st.toast("Thanks. Stories with several reports are hidden until they're looked at.")
                    st.rerun()

st.markdown(
    '<div class="com-note" style="margin-top:1.5rem">Stories are people\'s own experiences, not legal advice, and '
    "what happened to them may not apply to you. For your situation, ask the "
    '<a href="assistant" target="_self">assistant</a> or talk to a lawyer or legal clinic.'
    + ("" if community.lasting() else " Stories are kept only until the app restarts, until the community database is set up.")
    + "</div>", unsafe_allow_html=True)

footer()
