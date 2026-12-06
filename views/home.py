"""Home page: the landing page for The Bridge.

Hero (with a stack of real law excerpts), a strip of real numbers, how it
works, what it covers, how answers are checked, and a closing call to action.
Every number on this page is read from the data or the latest test run.
"""

import html

import streamlit as st

from get_laws import PROVINCE_LAWS, cite
from results_summary import latest_result
from ui import LAWS, current_lookup, footer, section_counts, start_chat

sections = sum(section_counts().values())
law_count = len(LAWS) + len(PROVINCE_LAWS)
result = latest_result()

# A coverage card was clicked: open the chat with its example question.
if "ask" in st.query_params:
    question = st.query_params["ask"]
    karen = st.query_params.get("karen") == "1"
    st.query_params.clear()
    start_chat(question, karen=karen)


def excerpt(law, number, limit=170):
    """The saved text of one section (shortened), straight from the law data."""
    text = current_lookup().get((law, number), {}).get("text", "").strip()
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "…"
    return html.escape(text)


HOME_STYLE = """
<style>
/* Home only: wide page with equal 80px side margins */
.block-container { max-width: none !important; padding-left: 80px !important; padding-right: 80px !important;
                   padding-top: 0 !important; padding-bottom: 0 !important; }
.home-sec { padding: 110px 0; min-height: 78vh; display: flex; flex-direction: column; justify-content: center; }
.home-sec h2 { font-size: 2.9rem !important; line-height: 1.08; margin: 0 0 .9rem; padding: 0; max-width: 760px; }
.home-sec .sub { font-size: 1.1rem; color: var(--soft); max-width: 600px; margin: 0 0 3rem; line-height: 1.6; }
.eyebrow-up { font-size: .78rem; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; color: var(--red);
              margin-bottom: 1.1rem; }

/* Hero: words on the left, the stack of law excerpts on the right */
.home-hero { min-height: calc(100vh - 3.75rem - 118px); display: grid; grid-template-columns: 1.05fr .95fr;
             gap: 64px; align-items: center; padding: 72px 0 56px; }
.home-hero h1 { font-size: 3.7rem !important; line-height: 1.04; margin: 0 0 1.4rem; padding: 0; max-width: 700px; }
.home-hero .lead { font-size: 1.2rem; line-height: 1.6; color: var(--soft); max-width: 540px; margin: 0 0 2.2rem; }
.ctas { display: flex; flex-wrap: wrap; gap: .8rem; margin-bottom: 2.2rem; }
.btn { display: inline-flex; align-items: center; justify-content: center; min-height: 48px; padding: 0 1.4rem;
       border-radius: var(--r-s); font-weight: 600; font-size: 1rem; background-image: none !important;
       transition: background-color .15s, color .15s, border-color .15s, transform .15s ease-out; }
.btn:hover { transform: translateY(-1px); }
.btn:active { transform: scale(.98); }
.btn-fill { background-color: var(--red); color: #FFFFFF !important; border: 1px solid var(--red); }
.btn-fill:hover { background-color: var(--red-dark); border-color: var(--red-dark); }
.btn-line { color: var(--ink) !important; border: 1px solid var(--line-2); background-color: transparent; }
.btn-line:hover { border-color: var(--red); color: var(--red) !important; background-color: #FBF4F2; }
.hero-facts { display: flex; flex-direction: column; gap: .45rem; font-size: .95rem; color: var(--soft); }
.hero-facts span::before { content: "\\2014"; color: var(--gold); margin-right: .6rem; }

/* The one depth moment: three law excerpts stacked like documents; they fan out on hover */
.stack { position: relative; height: 440px; perspective: 1400px; }
.doc { position: absolute; left: 50%; top: 50%; width: 400px; max-width: 88%; padding: 30px 32px; border-radius: var(--r-l);
       background: var(--panel); border: 1px solid var(--line); box-shadow: 0 24px 50px -24px rgba(28,25,23,.35);
       transition: transform .5s cubic-bezier(.2,.7,.2,1); }
.doc-3 { transform: translate(-50%, -50%) translate(70px, -86px) rotate(6deg); }
.doc-2 { transform: translate(-50%, -50%) translate(-66px, -48px) rotate(-5deg); background: var(--panel-2); }
.doc-1 { transform: translate(-50%, -50%) translate(0, 22px) rotate(-1deg); background: var(--red); border-color: var(--red);
         box-shadow: 0 30px 60px -24px rgba(78,20,28,.55); }
.stack:hover .doc-3 { transform: translate(-50%, -50%) translate(104px, -124px) rotate(9deg); }
.stack:hover .doc-2 { transform: translate(-50%, -50%) translate(-100px, -80px) rotate(-8deg); }
.stack:hover .doc-1 { transform: translate(-50%, -50%) translate(0, 40px) rotate(0deg); }
.doc .law { display: block; font-size: .74rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
            color: var(--muted); margin-bottom: .8rem; }
.doc .words { font-family: var(--display); display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; font-size: 1.05rem; line-height: 1.5; color: var(--soft); margin: 0; }
.doc-1 .law { color: rgba(255,255,255,.72); }
.doc-1 .words { -webkit-line-clamp: unset; font-style: italic; font-size: 1.35rem; color: #FFFFFF; }
.doc .cite-line { display: flex; justify-content: space-between; align-items: center; margin-top: 1.3rem; padding-top: 1rem;
                  border-top: 1px solid rgba(255,255,255,.22); font-size: .85rem; color: rgba(255,255,255,.85); }
.doc .cite-line b { color: #FFFFFF; font-weight: 600; }
.doc .cite-line i { color: var(--gold); font-style: normal; }

/* Stat strip under the hero */
.stat-bar { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--line);
            border-bottom: 1px solid var(--line); }
.stat-bar > div { padding: 28px 28px 26px; border-left: 1px solid rgba(176,141,62,.45); }
.stat-bar > div:first-child { border-left: 0; padding-left: 0; }
.stat-bar b { display: block; font-family: var(--display); font-weight: 500; font-size: 2.2rem; line-height: 1.1; color: var(--ink); }
.stat-bar span { font-size: .92rem; color: var(--muted); }

/* How it works: three numbered cards */
.how { display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; }
.how > div { background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-l); padding: 34px 30px;
             transition: transform .2s ease-out, box-shadow .2s ease-out, border-color .2s; }
.how > div:hover { transform: translateY(-3px); box-shadow: var(--shadow-lg); border-color: var(--line-2); }
.how .n { font-family: var(--display); font-size: 2.6rem; line-height: 1; color: var(--red); margin-bottom: 1.4rem; display: block; }
.how b { display: block; font-size: 1.2rem; margin-bottom: .55rem; }
.how p { margin: 0; font-size: .98rem; line-height: 1.6; color: var(--soft); }

/* Coverage: a tinted full-width band */
.band { background: var(--panel-2); margin-left: -80px; margin-right: -80px; padding-left: 80px; padding-right: 80px; }
.cover { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; }
a.cover-card { display: flex; flex-direction: column; gap: .5rem; background: var(--panel); border: 1px solid var(--line);
               border-radius: var(--r-l); padding: 28px; color: var(--ink) !important; background-image: none !important;
               transition: transform .2s ease-out, box-shadow .2s ease-out, border-color .2s; }
a.cover-card:hover { transform: translateY(-3px); box-shadow: var(--shadow-lg); border-color: var(--line-2); }
.cover-card b { font-family: var(--display); font-weight: 500; font-size: 1.45rem; }
.cover-card span { font-size: .93rem; line-height: 1.55; color: var(--soft); }
.cover-card .where { font-size: .8rem; color: var(--muted); }
.cover-card .try { margin-top: auto; padding-top: .8rem; font-size: .9rem; font-weight: 600; color: var(--red);
                   background: linear-gradient(var(--red), var(--red)) 0 100% / 0 1px no-repeat; width: fit-content;
                   transition: background-size .2s ease-out; }
a.cover-card:hover .try { background-size: 100% 1px; }
.cover-note { margin-top: 1.6rem; font-size: .95rem; color: var(--soft); max-width: 760px; }

/* Accuracy and sources: two columns */
.trust-cols { display: grid; grid-template-columns: 1.1fr .9fr; gap: 72px; align-items: start; }
.trust-cols p { font-size: 1.05rem; line-height: 1.7; color: var(--soft); margin: 0 0 1.1rem; }
.checks { display: flex; flex-direction: column; }
.checks > div { display: grid; grid-template-columns: 2rem 1fr; gap: .4rem; padding: 1.2rem 0; border-top: 1px solid var(--line); }
.checks > div:last-child { border-bottom: 1px solid var(--line); }
.checks i { font-style: normal; color: var(--gold); font-size: 1.2rem; line-height: 1.4; }
.checks b { display: block; font-size: 1.05rem; margin-bottom: .2rem; }
.checks span { font-size: .93rem; color: var(--soft); line-height: 1.55; }

/* Closing band */
.closer { background: var(--red); margin: 0 -80px; padding: 96px 80px; text-align: center; }
.closer h2 { color: #FFFFFF !important; font-size: 2.6rem !important; margin: 0 0 .7rem; padding: 0; }
.closer p { color: rgba(255,255,255,.82); font-size: 1.1rem; margin: 0 0 2rem; }
.btn-paper { background-color: var(--bg); color: var(--red) !important; border: 1px solid var(--bg); }
.btn-paper:hover { background-color: #FFFFFF; }

@media (max-width: 960px) {
    .home-hero { grid-template-columns: 1fr; gap: 24px; min-height: 0; }
    .how, .cover { grid-template-columns: 1fr 1fr; }
    .trust-cols { grid-template-columns: 1fr; gap: 32px; }
}
@media (max-width: 640px) {
    .block-container { padding-left: 20px !important; padding-right: 20px !important; }
    .band { margin-left: -20px; margin-right: -20px; padding-left: 20px; padding-right: 20px; }
    .closer { margin: 0 -20px; padding: 72px 20px; }
    .home-hero { padding: 40px 0 24px; }
    .home-hero h1 { font-size: 2.5rem !important; }
    .home-hero .lead { font-size: 1.05rem; }
    .btn { width: 100%; }
    .stack { height: 340px; }
    .doc { width: 300px; padding: 22px 24px; }
    .doc-3 { transform: translate(-50%, -50%) translate(26px, -70px) rotate(5deg); }
    .doc-2 { transform: translate(-50%, -50%) translate(-26px, -44px) rotate(-4deg); }
    .stack:hover .doc-3 { transform: translate(-50%, -50%) translate(34px, -92px) rotate(6deg); }
    .stack:hover .doc-2 { transform: translate(-50%, -50%) translate(-34px, -62px) rotate(-5deg); }
    .doc { max-width: 82%; }
    .doc-1 .words { font-size: 1.1rem; }
    .stat-bar { grid-template-columns: 1fr 1fr; }
    .stat-bar > div { padding: 20px 16px; }
    .stat-bar > div:nth-child(3) { border-left: 0; padding-left: 0; border-top: 1px solid var(--line); }
    .stat-bar > div:nth-child(4) { border-top: 1px solid var(--line); }
    .stat-bar b { font-size: 1.7rem; }
    .home-sec { padding: 72px 0; min-height: 0; }
    .home-sec h2, .closer h2 { font-size: 2rem !important; }
    .how, .cover { grid-template-columns: 1fr; }
}
@media (prefers-reduced-motion: reduce) { .doc, .how > div, a.cover-card { transition: none; } }
</style>
"""
st.markdown(HOME_STYLE, unsafe_allow_html=True)

# ---- Hero ------------------------------------------------------------------------
RTA, CCQ, BC_RTA = "Residential Tenancies Act, 2006", "Civil Code of Québec", "B.C. Residential Tenancy Act"
st.markdown(
    f"""
    <div class="home-hero">
      <div>
        <div class="eyebrow-up">Grounded in Canadian statutes and regulations</div>
        <h1>An AI research assistant for Canadian law</h1>
        <p class="lead">Ask a question in plain language. The Bridge finds the sections of law that apply in your
          province or territory and answers from them, citing every point.</p>
        <div class="ctas">
          <a class="btn btn-fill" href="/assistant" target="_self">Ask a question</a>
          <a class="btn btn-line" href="#how-it-works" target="_self">See how it works</a>
        </div>
        <div class="hero-facts">
          <span>{law_count} laws and {sections:,} sections searched</span>
          <span>12 provinces and territories, plus federal travel and phone rules</span>
        </div>
      </div>
      <div class="stack" aria-hidden="true">
        <div class="doc doc-3"><span class="law">{CCQ}</span>
          <p class="words">{excerpt(CCQ, "1904", 110)}</p></div>
        <div class="doc doc-2"><span class="law">{BC_RTA}</span>
          <p class="words">{excerpt(BC_RTA, "19", 110)}</p></div>
        <div class="doc doc-1"><span class="law">{RTA} (Ontario)</span>
          <p class="words">“{excerpt(RTA, "14")}”</p>
          <div class="cite-line"><b>{cite(RTA, "14")}</b><i>Cited answer</i></div></div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Stat strip (real numbers only) ---------------------------------------------
test_stat = (f'<div><b>{result["correct"]}/{result["total"]}</b><span>test questions right, {result["date"]}</span></div>'
             if result else '<div><b>Cited</b><span>every answer</span></div>')
st.markdown(
    f"""
    <div class="stat-bar">
      <div><b>{law_count}</b><span>laws indexed</span></div>
      <div><b>{sections:,}</b><span>sections of law searched</span></div>
      <div><b>12</b><span>provinces and territories</span></div>
      {test_stat}
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- How it works -----------------------------------------------------------------
st.markdown(
    """
    <div class="home-sec" id="how-it-works">
      <div class="eyebrow-up">How it works</div>
      <h2>Three steps from your question to the law</h2>
      <p class="sub">No legal terms needed. You describe what happened; The Bridge does the searching.</p>
      <div class="how">
        <div><span class="n">01</span><b>Ask in plain language</b>
          <p>Describe what happened in your own words and pick your province or territory.</p></div>
        <div><span class="n">02</span><b>It searches the real law</b>
          <p>It looks through every section of the laws it covers and keeps the ones that match your situation.</p></div>
        <div><span class="n">03</span><b>A cited, checkable answer</b>
          <p>The answer is written only from those sections, and each point links to the section it came from.</p></div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Coverage (only areas the data really covers) ---------------------------------
COVERAGE = [
    ("Renting", "Deposits, rent increases, repairs, notice and evictions.",
     "Every province and territory", "My landlord is trying to kick me out. What are my rights?", False),
    ("Work", "Pay, overtime, vacation, notice and getting fired.",
     "Every province and territory", "I got fired without warning. Do they owe me anything?", False),
    ("Buying things", "Refunds, cancelling contracts, door-to-door sales and repairs.",
     "Every province and territory", "Someone sold me something at my door yesterday and I want to cancel.", False),
    ("Human rights", "Discrimination at work, in housing and in services.",
     "Every province and territory", "My landlord won't rent to me because I have kids. Is that legal?", False),
    ("Flights and phone plans", "Delays, cancellations, lost bags, and cancelling a phone contract.",
     "Federal rules, all of Canada", "The airline lost my checked suitcase for more than 21 days. What does it have to pay me?", False),
    ("Refunds, the firm way", "Karen Mode: a wrong order or a refused return, with the business's own policy and what to say.",
     "Company policies plus the law", "My DoorDash order arrived missing two items. What can I get?", True),
]
cards = "".join(
    f'<a class="cover-card" href="/?ask={html.escape(q.replace(" ", "+"))}{"&karen=1" if karen else ""}" target="_self">'
    f'<b>{title}</b><span>{what}</span><span class="where">{where}</span><span class="try">Ask an example</span></a>'
    for title, what, where, q, karen in COVERAGE
)
st.markdown(
    f"""
    <div class="band"><div class="home-sec" id="coverage">
      <div class="eyebrow-up">Coverage</div>
      <h2>Areas of law it covers</h2>
      <p class="sub">Choose an area to start with an example question.</p>
      <div class="cover">{cards}</div>
      <p class="cover-note">Ontario has more: family law, benefits, health records, driving and other everyday laws
        ({len(LAWS)} Ontario laws in all). The full list is on the <a href="/how-it-works" target="_self">How it works</a> page.</p>
    </div></div>
    """,
    unsafe_allow_html=True,
)

# ---- Accuracy and sources -----------------------------------------------------------
score = (f" In the latest full test ({result['date']}), {result['correct']} of {result['total']} answers were graded "
         f"correct.") if result else ""
st.markdown(
    f"""
    <div class="home-sec" id="accuracy">
      <div class="eyebrow-up">Accuracy and sources</div>
      <h2>Answers checked against the law they cite</h2>
      <div class="trust-cols">
        <div>
          <p>The Bridge never answers from memory. It writes only from the sections it found, and a checker confirms
            that every section an answer cites exists and says what the answer claims.</p>
          <p>When it might be guessing, it tells you. Ask <b>How sure is this?</b> under any answer and it answers
            the same question five times and compares the answers. If they disagree, you see a low score and a
            "talk to a professional" box, with free legal help nearby.{score}</p>
          <p><a href="/how-it-works" target="_self">Read how it's tested</a></p>
        </div>
        <div class="checks">
          <div><i>✓</i><div><b>Cited to the source</b><span>Every point links to the section of law it came from.</span></div></div>
          <div><i>✓</i><div><b>Flags low-confidence answers</b><span>A low score shows a "talk to a professional" box.</span></div></div>
          <div><i>✓</i><div><b>Specific to where you live</b><span>Your province or territory's own law. Legal information, not legal advice.</span></div></div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Closing band ---------------------------------------------------------------------
st.markdown(
    """
    <div class="closer">
      <h2>Ask about your situation</h2>
      <p>Free, with no account needed.</p>
      <a class="btn btn-paper" href="/assistant" target="_self">Ask a question</a>
    </div>
    """,
    unsafe_allow_html=True,
)

footer()
