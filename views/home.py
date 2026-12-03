"""Home page: a short, visual landing page for The Bridge.

Hero with the ask box, how it works, a preview of a real answer, topic tiles,
Karen Mode, why trust it, and a final call to action.
"""

import streamlit as st

from ui import LAWS, STATIC, TOPIC_PHOTOS, footer, law_dates, section_counts, start_chat
from results_summary import latest_result

collected, _ = law_dates()
sections = sum(section_counts().values())
result = latest_result()


def section(title, line=""):
    st.markdown(f'<div class="sec"><h2>{title}</h2>' + (f"<p>{line}</p>" if line else "") + "</div>",
                unsafe_allow_html=True)


# ---- 1. Hero: words and the ask box on the left, the bridge on the right -------
words, art = st.columns([1.1, 1], vertical_alignment="center", gap="large")
with words:
    st.markdown(
        """
        <div class="hero hero-left">
          <div class="badge"><span class="live"></span>Your rights, in plain words</div>
          <h1>You deserve justice.<br>We help you get there.</h1>
          <p class="lead">Ask about your rights in Ontario. Get a plain answer from the real law.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key="ask-box"):
        with st.form("ask", border=True, clear_on_submit=True):
            question = st.text_area("Your question", label_visibility="collapsed", height=80,
                                    placeholder="What happened? Describe it in your own words.")
            _, send = st.columns([2, 1.3], vertical_alignment="center")
            asked = send.form_submit_button("Ask The Bridge", type="primary", use_container_width=True)
        if asked and question.strip():
            start_chat(question.strip())
        with st.container(key="pills", horizontal=True):
            for i, text in enumerate(["My landlord is evicting me", "Fired without notice", "Air Canada lost my bag"]):
                if st.button(text, key=f"pill-{i}"):
                    start_chat(text)
    st.markdown('<div class="trust trust-left"><span>Free</span><span>Cites the law</span>'
                '<span>Information, not advice</span></div>', unsafe_allow_html=True)
with art:
    st.markdown(f'<img class="hero-art" src="{STATIC}/bridge-hero.svg" alt="A red suspension bridge over water">',
                unsafe_allow_html=True)

# ---- 2. How it works -------------------------------------------------------------
section("How it works")
st.markdown(
    """
    <div class="flow">
      <div><span class="icon-chip mi">chat</span><b>Tell us what happened</b>
        <span>In your own words, in any language.</span></div>
      <div><span class="icon-chip mi">travel_explore</span><b>It finds the law</b>
        <span>It searches every section of the laws it covers.</span></div>
      <div><span class="icon-chip mi">verified</span><b>You get a cited answer</b>
        <span>Every point links to its source.</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- 3. Product preview (shortened from a real answer in a test run) -----------
section("Plain answers, with sources")
st.markdown(
    """
    <div class="preview">
      <div class="bar"><i></i><i></i><i></i></div>
      <div class="q">My mechanic charged way more than the estimate.</div>
      <div class="a">That sounds frustrating. Under the Consumer Protection Act, 2002, a repairer cannot charge more
        than 10 per cent above a written estimate for the work. A repairer also cannot charge for work you did
        not authorize.</div>
      <span class="cite"><span class="mi">gavel</span>Consumer Protection Act, 2002 · s. 58(2)</span>
      <span class="cite"><span class="mi">gavel</span>Consumer Protection Act, 2002 · s. 58(1)</span>
      <div class="note">Shortened from a real answer in a test run on Dec 2, 2026.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- 4. What it helps with --------------------------------------------------------
section("What it helps with", "Tap a topic to start with an example.")
TOPICS = [
    ("Renting", "My landlord is trying to kick me out. What are my rights?"),
    ("Work", "I got fired without warning. Do they owe me anything?"),
    ("Buying", "Someone sold me something at my door yesterday and I want to cancel."),
    ("Family", "We're separating. Who decides where the kids live?"),
    ("Benefits", "Who can get Ontario Works?"),
    ("Human rights", "My landlord won't rent to me because I have kids. Is that legal?"),
    ("Health", "How do I get a copy of my medical records?"),
    ("Driving", "What happens if I get caught speeding 50 km/h over the limit?"),
]
# Each tile shows its photo, darkened at the bottom so the white title stays readable.
st.markdown("<style>" + "".join(
    f".st-key-tile-{title.replace(' ', '-')} button {{ background-image: linear-gradient(180deg, rgba(17,26,43,0) 35%, "
    f"rgba(17,26,43,.78) 100%), url('{STATIC}/{TOPIC_PHOTOS[title]}') !important; }}"
    for title, _ in TOPICS) + "</style>", unsafe_allow_html=True)
with st.container(key="tiles"):
    for title, example in TOPICS:
        if st.button(title, key=f"tile-{title.replace(' ', '-')}"):
            start_chat(example)

# ---- 5. Karen Mode -----------------------------------------------------------------
st.write("")
st.write("")
with st.container(key="karen-box"):
    text, action = st.columns([2.2, 1], vertical_alignment="center", gap="large")
    with text:
        st.markdown(
            '<div class="eyebrow">Karen Mode</div>'
            '<h2 class="section-title" style="font-size:1.7rem !important">Wrong order? Double charge?</h2>'
            '<p class="muted" style="margin:0">Get the policy, the law, and what to say to get your money back.</p>',
            unsafe_allow_html=True,
        )
    with action:
        if st.button("Try Karen Mode", type="primary", use_container_width=True, key="karen-try"):
            st.session_state["karen"] = True
            st.switch_page("views/assistant.py")

# ---- 6. Why trust it (real numbers only) -------------------------------------------
section("Why you can trust it")
test_tile = (f'<div><b>{result["correct"]} / {result["total"]}</b><span>test questions right '
             f'({result["date"]})</span></div>') if result else ""
st.markdown(
    f"""
    <div class="trust-tiles">
      <div><b>{len(LAWS)}</b><span>Ontario laws, law text from {collected}</span></div>
      <div><b>{sections:,}</b><span>sections of law searched</span></div>
      {test_tile}
      <div><b class="mi" style="color:var(--red-soft)">fact_check</b><span>Checks its own answers.</span><br>
        <a href="/how-it-works" target="_self">See how</a></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- 7. Final call to action ---------------------------------------------------------
st.write("")
st.write("")
with st.container(key="cta-box"):
    st.markdown('<div class="cta"><h2>Not sure where you stand?</h2>'
                "<p>Ask The Bridge. It's free and shows its sources.</p></div>", unsafe_allow_html=True)
    _, middle, _ = st.columns([2, 1.3, 2])
    if middle.button("Ask The Bridge", type="primary", use_container_width=True, key="cta-bottom"):
        st.switch_page("views/assistant.py")

footer()
