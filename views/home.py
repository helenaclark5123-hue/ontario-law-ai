"""Home page: The Bridge as an AI legal assistant. Ask right away, see what it
can do, how it works, and the topics it covers."""

import streamlit as st

from get_laws import REGULATIONS
from policies import load_policies
from ui import GROUPS, LAWS, footer, grid, law_dates, number_word, section_counts, start_chat

collected, _ = law_dates()
sections = sum(section_counts().values())

SUGGESTIONS = [
    "My landlord is trying to evict me",
    "Air Canada lost my bag",
    "I was fired without notice",
    "Can I cancel my phone contract?",
]

# ---- Hero: what it is, and a box to ask right away ---------------------------
st.markdown(
    """
    <div class="hero">
      <div class="badge"><span class="live"></span>AI legal assistant for Ontario</div>
      <h1>You deserve justice.<br>We help you get there.</h1>
      <p class="lead">Describe your problem in your own words. The Bridge finds the laws and rules that
      apply, explains them in plain language, and cites the exact section for every point.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.container(key="ask-box"):
    with st.form("ask", border=True, clear_on_submit=True):
        question = st.text_area(
            "Your question", label_visibility="collapsed", height=90,
            placeholder="For example: My landlord gave me 30 days' notice because his son is moving in. "
                        "Is that allowed?",
        )
        hint, send = st.columns([4, 1], vertical_alignment="center")
        hint.caption("You can attach letters, notices or photos once the chat opens.")
        asked = send.form_submit_button("Ask", type="primary", icon=":material/arrow_upward:",
                                        use_container_width=True)
    if asked and question.strip():
        start_chat(question.strip())

    with st.container(key="pills", horizontal=True, horizontal_alignment="center"):
        for i, text in enumerate(SUGGESTIONS):
            if st.button(text, key=f"pill-{i}"):
                start_chat(text)

st.markdown(
    '<div class="trust"><span>Free to use</span><span>Every point cites the law</span>'
    '<span>Your files aren\'t stored</span><span>Information, not legal advice</span></div>',
    unsafe_allow_html=True,
)

# ---- What the assistant can do -----------------------------------------------
st.write("")
st.write("")
st.markdown(
    """
    <div class="center">
      <div class="eyebrow">What it can do</div>
      <h2 class="section-title">An assistant that reads the law for you</h2>
      <p class="section-lead">Built to help people who can't easily get a lawyer understand where they stand,
      and walk into any meeting prepared.</p>
    </div>
    <div class="features">
      <div class="feature"><div class="icon">gavel</div><b>Explains your rights</b>
        <span>Plain-language answers from the actual text of Ontario law, with the section for every point.</span></div>
      <div class="feature"><div class="icon">description</div><b>Reads your documents</b>
        <span>Attach a notice, lease, pay stub or screenshot and it points out the dates, amounts and wording that matter.</span></div>
      <div class="feature"><div class="icon">flight</div><b>Checks company policies</b>
        <span>Federal air travel and telecom rules, plus the published policies of airlines and major stores.</span></div>
      <div class="feature"><div class="icon">assignment</div><b>Gets you ready</b>
        <span>A one-page summary to bring to a lawyer or clinic, and links to free legal help near you.</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Karen Mode ---------------------------------------------------------------
st.write("")
with st.container(key="karen-box"):
    text, action = st.columns([2.2, 1], vertical_alignment="center", gap="large")
    with text:
        st.markdown(
            '<div class="eyebrow">New: Karen Mode</div>'
            '<h2 class="section-title" style="font-size:1.7rem !important">Wrong order? Double charge? Refused return?</h2>'
            '<p class="muted" style="margin:0">Turn on Karen Mode for small disputes with a business. The Bridge '
            "checks the business's own policy and the law, tells you what you can ask for, and gives you polite, "
            "firm talk tracks for what to say in person and what to write to get your money back.</p>",
            unsafe_allow_html=True,
        )
    with action:
        if st.button("Try Karen Mode  →", type="primary", use_container_width=True, key="karen-try"):
            st.session_state["karen"] = True
            st.switch_page("views/assistant.py")
        if st.button("The restaurant got my order wrong", use_container_width=True, key="karen-ex"):
            start_chat("The restaurant got my order wrong and won't fix it. What can I do?", karen=True)

# ---- Numbers -----------------------------------------------------------------
st.write("")
st.write("")
st.markdown(
    f"""
    <div class="stats">
      <div class="stat"><b>{len(LAWS)}</b><span>Ontario laws, plus {len(REGULATIONS)} regulations</span></div>
      <div class="stat"><b>{sections:,}</b><span>sections of law searched</span></div>
      <div class="stat"><b>{len(load_policies())}</b><span>federal rules and company policies</span></div>
      <div class="stat"><b>{collected}</b><span>law text last updated</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- How it works -------------------------------------------------------------
st.write("")
st.write("")
st.markdown(
    f"""
    <div class="center">
      <div class="eyebrow">How it works</div>
      <h2 class="section-title">Answers from the law itself, not from memory</h2>
      <p class="section-lead">The AI is only allowed to use the sources it finds, and it says so when they
      don't cover your question.</p>
    </div>
    <div class="steps">
      <div class="step"><div class="step-num">STEP 1</div><b>Describe what's happening</b>
        <span>Write it the way you'd tell a friend. It asks a follow-up question if it needs more details.</span></div>
      <div class="step"><div class="step-num">STEP 2</div><b>It finds what applies</b>
        <span>Your words are matched against every section of the {number_word(len(LAWS))} Acts, their
        regulations, and the policy library, even if you don't know the legal terms.</span></div>
      <div class="step"><div class="step-num">STEP 3</div><b>You get a cited answer</b>
        <span>Every point names its source, and you can open the original text to check it yourself.</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Topics -------------------------------------------------------------------
st.write("")
st.write("")
st.markdown(
    """
    <div class="center">
      <div class="eyebrow">Topics</div>
      <h2 class="section-title">What people ask about</h2>
      <p class="section-lead">Pick an example to start, or just describe your own situation.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
for tab, names in zip(st.tabs(list(GROUPS)), GROUPS.values()):
    with tab:
        for column, (law, info) in grid((n, LAWS[n]) for n in names):
            with column, st.container(border=True, key=f"card-{info['topic'].lower().replace(' ', '-')}"):
                st.markdown(
                    f'<div class="card-title">{info["topic"]}</div><div class="card-law">{law}</div>'
                    f'<div class="card-text">{info["about"]}</div>',
                    unsafe_allow_html=True,
                )
                for i, example in enumerate(info["examples"]):
                    if st.button(f"{example}  →", key=f"ex-{law}-{i}", type="tertiary"):
                        start_chat(example)

# ---- Closing call to action ----------------------------------------------------
st.write("")
st.write("")
with st.container(key="cta-box"):
    st.markdown(
        '<div class="cta"><h2>Not sure where you stand?</h2>'
        "<p>Tell The Bridge what's going on. It's free, it shows its sources, and it can point you to free "
        "legal help when you need a person.</p></div>",
        unsafe_allow_html=True,
    )
    _, middle, _ = st.columns([2, 1.3, 2])
    if middle.button("Start a conversation  →", type="primary", use_container_width=True, key="cta-bottom"):
        st.switch_page("views/assistant.py")

footer()
