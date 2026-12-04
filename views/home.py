"""Home page: a short, visual landing page for The Bridge.

Hero with the ask box, how it works, a preview of a real answer, topic tiles,
Karen Mode, why trust it, and a final call to action.
"""

import streamlit as st

from get_laws import PROVINCE_LAWS
from ui import KAREN_BAND_STYLE, LAWS, STATIC, TOPIC_PHOTOS, footer, law_dates, section_counts, start_chat
from results_summary import latest_result

collected, _ = law_dates()
sections = sum(section_counts().values())
result = latest_result()


def section(title, line=""):
    st.markdown(f'<div class="sec"><h2>{title}</h2>' + (f"<p>{line}</p>" if line else "") + "</div>",
                unsafe_allow_html=True)


# ---- 1. Hero: the bridge big in the background, the name and headline in front --
st.markdown(
    f"""
    <div class="hero-banner" style="background-image: url('{STATIC}/bridge-lineart.svg')">
      <div class="hero-words">
        <div class="hero-kicker">Ontario · B.C. · Alberta · Your rights, in plain words</div>
        <div class="hero-name">The Bridge</div>
        <h1>You deserve justice. <em>We help you get there.</em></h1>
        <p class="lead">Ask about your rights in Ontario, B.C. or Alberta. Get a plain answer from the real law.</p>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
with st.container(key="ask-box"):
    with st.form("ask", border=True, clear_on_submit=True):
        question = st.text_area("Your question", label_visibility="collapsed", height=80,
                                placeholder="What happened? Describe it in your own words.")
        _, send = st.columns([3, 1.2], vertical_alignment="center")
        asked = send.form_submit_button("Ask The Bridge", type="primary", use_container_width=True)
    if asked and question.strip():
        start_chat(question.strip())
    with st.container(key="pills", horizontal=True, horizontal_alignment="center"):
        for i, text in enumerate(["My landlord is evicting me", "Fired without notice", "Air Canada lost my bag"]):
            if st.button(text, key=f"pill-{i}"):
                start_chat(text)
st.markdown('<div class="trust"><span>Free</span><span>Cites the law</span><span>Information, not advice</span></div>',
            unsafe_allow_html=True)

# ---- Karen Mode: a big, loud section right after the hero ----------------------
st.markdown(KAREN_BAND_STYLE, unsafe_allow_html=True)
with st.container(key="karen-hero"):
    st.markdown(
        """
        <span class="kb-tag">New</span>
        <div class="kb-title">Karen Mode</div>
        <div class="kb-sub">Wrong order? Double charge? Refused return? <span>Get your money back. Keep your dignity.</span></div>
        <div class="kb-grid">
          <div class="kb-steps">
            <div class="kb-step"><div class="kb-num">1</div><div><b>Where you stand</b>
              <span>The business's own policy and the law, side by side.</span></div></div>
            <div class="kb-step"><div class="kb-num">2</div><div><b>What to ask for</b>
              <span>A refund, a redo, a credit, and whether it's a right or a request.</span></div></div>
            <div class="kb-step"><div class="kb-num">3</div><div><b>What to say</b>
              <span>Polite, firm talk tracks, plus a message ready to copy.</span></div></div>
          </div>
          <div class="kb-msg"><div class="kb-label">Talk track: ready to send</div>
            <p>My order [order number] from [restaurant] on [date] arrived missing two items: [item 1] and
            [item 2]. I'd like a credit or refund for these items, or redelivery if it's available.</p>
            <p class="kb-note">From a real Karen Mode answer in a test run, Dec 2, 2026.</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    _, cta, _ = st.columns([1, 1.3, 1])
    if cta.button("Turn on Karen Mode", use_container_width=True, key="karen-try"):
        st.session_state["karen"] = True
        st.switch_page("views/assistant.py")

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

# ---- 6. Why trust it (real numbers only) -------------------------------------------
section("Why you can trust it")
test_tile = (f'<div><b>{result["correct"]} / {result["total"]}</b><span>test questions right '
             f'({result["date"]})</span></div>') if result else ""
st.markdown(
    f"""
    <div class="trust-tiles">
      <div><b>{len(LAWS) + len(PROVINCE_LAWS)}</b><span>laws in Ontario, B.C. and Alberta, law text from {collected}</span></div>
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
