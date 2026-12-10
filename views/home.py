"""Home page: the landing page for The Bridge (navy and gold, from Helena's design).

Hero (night photo of a bridge, the name fading in), a strip of real numbers,
how it works, what it covers, how answers are checked, and a closing call to
action. Every number on this page is read from the data or the latest test run.
"""

import html
from urllib.parse import quote_plus

import streamlit as st

from get_laws import FEDERAL_LAWS, PROVINCE_LAWS, PROVINCES
from results_summary import latest_result
from ui import GROUPS, LAWS, STATIC, footer, section_counts, start_chat

sections = sum(section_counts().values())
law_count = len(LAWS) + len(PROVINCE_LAWS) + len(FEDERAL_LAWS)
result = latest_result()

# A coverage card was clicked: open the chat with its example question.
if "ask" in st.query_params:
    question = st.query_params["ask"]
    karen = st.query_params.get("karen") == "1"
    st.query_params.clear()
    start_chat(question, karen=karen)
# "Start a resolution": open the chat with the Consumer Resolution Bot on.
if st.query_params.get("resolve") == "1":
    st.query_params.clear()
    st.session_state["karen"] = True
    st.switch_page("views/assistant.py")

HOME_STYLE = """
<style>
/* Home only: wide page with equal 80px side margins */
.block-container { max-width: none !important; padding-left: 80px !important; padding-right: 80px !important;
                   padding-top: 0 !important; padding-bottom: 0 !important; }
.full { margin-left: -80px; margin-right: -80px; padding-left: 80px; padding-right: 80px; }
.kicker { font-size: 13px; letter-spacing: .09em; text-transform: uppercase; color: var(--gold); font-weight: 600; }
.home-sec { padding-top: 120px; padding-bottom: 120px; }
.home-sec h2 { font-size: 38px !important; font-weight: 500 !important; line-height: 1.15; margin: 14px 0 0; padding: 0; color: var(--ink); }
.sec-head { max-width: 640px; margin-bottom: 64px; }

/* Hero: the bridge at night, words at the bottom left */
/* Fill the first screen and centre the text, so the title and buttons show on opening. */
.hero-wrap { position: relative; min-height: calc(100vh - 80px); display: flex; align-items: center; padding-top: 56px; padding-bottom: 72px;
             box-sizing: border-box; overflow: hidden; background-size: cover; background-position: center 40%; }
.hero-wrap::before { content: ""; position: absolute; inset: 0;
    background: linear-gradient(to bottom, rgba(6,9,16,.25) 0%, rgba(6,9,16,.45) 45%, rgba(10,16,31,.88) 82%, #0A101F 100%); }
.hero-wrap::after { content: ""; position: absolute; inset: 0; background: rgba(10,16,31,.18); }
.hero-in { position: relative; z-index: 2; max-width: 620px; display: flex; flex-direction: column; align-items: flex-start; gap: 18px; }
.hero-in h1 { font-size: 96px !important; line-height: .94; font-weight: 600 !important; color: var(--ink); margin: 0; padding: 0;
              letter-spacing: -0.01em; }
.hero-in p { font-size: 19px; line-height: 1.55; color: var(--muted); max-width: 540px; margin: 0; }
.hero-btns { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 8px; }
.hero-stats { display: flex; flex-wrap: wrap; gap: 8px 36px; margin-top: 6px; font-size: 14px; color: var(--muted); }
.hero-stats strong { color: var(--ink); font-weight: 600; }

/* The title text fades in once, line by line */
@keyframes fadeUp { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }
.fade-1, .fade-2, .fade-3, .fade-4, .fade-5 { opacity: 0; animation: fadeUp 1s cubic-bezier(.22,.61,.36,1) forwards; }
.fade-1 { animation-duration: .9s; animation-delay: .15s; } .fade-2 { animation-delay: .4s; }
.fade-3 { animation-delay: .7s; } .fade-4 { animation-delay: 1s; } .fade-5 { animation-delay: 1.25s; }
@media (prefers-reduced-motion: reduce) { .fade-1, .fade-2, .fade-3, .fade-4, .fade-5 { animation: none; opacity: 1; } }

/* Buttons */
.btn { display: inline-flex; align-items: center; justify-content: center; padding: 16px 28px; border-radius: 8px;
       font-size: 16px; font-weight: 600; background-image: none !important; box-sizing: border-box;
       transition: background-color .25s ease, color .25s ease, border-color .25s ease, transform .25s ease; }
.btn-gold { background-color: var(--gold); color: var(--on-gold) !important; }
.btn-gold:hover { background-color: #E0C04A; transform: translateY(-1px); }
.btn-ghost { border: 1px solid var(--line); color: var(--ink) !important; }
.btn-ghost:hover { border-color: var(--gold); color: var(--gold) !important; }

/* Stat strip */
.stat-strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 24px; padding-top: 40px; padding-bottom: 40px;
              border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); text-align: center; }
.stat-strip b { display: block; font-family: var(--display); font-weight: 500; font-size: 30px; color: var(--gold); }
.stat-strip span { display: block; font-size: 13px; color: var(--muted); margin-top: 4px; }

/* Cards: lift and glow gold on hover */
.cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.step-card, a.area-card, .feature-card { background: var(--panel); border: 1px solid var(--line); box-sizing: border-box;
    transition: transform .3s ease, box-shadow .3s ease, border-color .3s ease; }
.step-card:hover, a.area-card:hover, .feature-card:hover { transform: translateY(-3px); box-shadow: 0 20px 40px rgba(0,0,0,.35);
    border-color: rgba(201,162,39,.4); }
.steps-grid { gap: 32px; }
.step-card { border-radius: 14px; padding: 36px; }
.step-num { width: 40px; height: 40px; border-radius: 8px; background: var(--gold); color: var(--on-gold); display: flex;
            align-items: center; justify-content: center; font-family: var(--display); font-size: 18px; margin-bottom: 22px; }
.step-card h3, a.area-card h3 { font-family: var(--display) !important; color: var(--ink); margin: 0 0 10px; padding: 0; }
.step-card h3 { font-size: 19px !important; font-weight: 600 !important; }
.step-card p { font-size: 15px; line-height: 1.6; color: var(--muted); margin: 0; }

/* Coverage band */
.coverage { background: var(--navy); }
.area-grid { gap: 24px; }
a.area-card { display: flex; flex-direction: column; border-radius: 12px; padding: 28px; color: var(--ink) !important;
              background-image: none !important; }
a.area-card h3 { font-size: 17px !important; font-weight: 600 !important; margin-bottom: 8px; }
a.area-card p { font-size: 14px; line-height: 1.55; color: var(--muted); margin: 0; }
a.area-card .where { font-size: 12px; color: rgba(237,241,250,.6); margin-top: 10px; }
a.area-card .try { margin-top: auto; padding-top: 14px; font-size: 14px; font-weight: 600; color: var(--gold); }
.sec-sub { font-size: 16px; line-height: 1.6; color: var(--muted); margin: 18px 0 0; }
.cover-group { margin-top: 56px; }
.cover-group:first-of-type { margin-top: 0; }
.group-title { font-family: var(--display) !important; font-size: 22px !important; font-weight: 500 !important;
                  color: var(--ink); margin: 0 0 20px; padding: 0; }
.group-title span { font-family: var(--sans); font-size: 13px; color: var(--gold); margin-left: 10px; font-weight: 600; }
.cover-note { margin: -8px 0 20px; font-size: 14px; color: var(--muted); }
.coverage .area-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 20px; }
a.area-card .tag { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--gold); font-weight: 600;
                   margin-bottom: 10px; }

/* Accuracy and sources */
.trust { display: flex; flex-wrap: wrap; gap: 64px; align-items: center; }
.trust > div:first-child { flex: 1 1 440px; }
.trust > div:last-child { flex: 1 1 380px; display: flex; flex-direction: column; gap: 16px; }
.trust h2 { font-size: 36px !important; }
.trust p { font-size: 16px; line-height: 1.65; color: var(--muted); max-width: 460px; margin: 20px 0 0; }
.feature-card { border-radius: 12px; padding: 22px 26px; display: flex; justify-content: space-between; align-items: center; gap: 16px; }
.feature-card span:first-child { font-size: 15px; font-weight: 500; color: var(--ink); }
.feature-card span:last-child { color: var(--gold); font-size: 18px; }

/* Closing band */
.closer { padding-top: 100px; padding-bottom: 100px; text-align: center; border-top: 1px solid var(--line);
          border-bottom: 1px solid var(--line); background: linear-gradient(135deg, #16213F, #0A101F); }
.closer h2 { font-size: 40px !important; font-weight: 500 !important; color: var(--ink); max-width: 600px; margin: 0 auto 20px; padding: 0; }
.closer p { font-size: 16px; color: var(--muted); max-width: 460px; margin: 0 auto 32px; }
.closer .btn { padding: 18px 36px; }

/* Consumer Resolution Bot band: the site's colours inverted, gold with navy */
.crb { background: #E8CF7A; color: #0F1830; display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
       gap: 64px; align-items: center; }
.crb .kicker { color: #0F1830; opacity: .75; }
.crb h2 { font-size: 64px !important; line-height: 1 !important; font-weight: 600 !important; color: #0F1830 !important; margin: 16px 0 0; }
.crb h2 em { font-style: italic; }
.crb p.lead { font-size: 19px; line-height: 1.55; color: #0F1830; margin: 22px 0 0; max-width: 540px; }
.crb .btn-navy { background-color: #0F1830; color: #F2D675 !important; margin-top: 30px; }
.crb .btn-navy:hover { background-color: #1B2A52; transform: translateY(-1px); }
.crb-steps { display: flex; flex-direction: column; gap: 14px; }
.crb-step { background: rgba(255,255,255,.28); border: 1px solid rgba(15,24,48,.22); border-radius: 12px; padding: 20px 24px; }
.crb-step b { display: block; font-size: 16px; color: #0F1830; margin-bottom: 4px; }
.crb-step span { font-size: 14px; line-height: 1.5; color: #1E2A4C; }
.crb-try { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
a.crb-pill { font-size: 14px; font-weight: 600; padding: 9px 16px; border-radius: 999px; background: #0F1830;
             color: #F2D675 !important; background-image: none !important; }
a.crb-pill:hover { background: #1B2A52; }
@media (max-width: 960px) { .crb { grid-template-columns: 1fr; gap: 40px; } .crb h2 { font-size: 48px !important; } }
@media (max-width: 640px) { .crb h2 { font-size: 38px !important; } .crb p.lead { font-size: 17px; } }

@media (max-width: 960px) {
    .cards, .coverage .area-grid { grid-template-columns: 1fr 1fr; }
    .hero-in h1 { font-size: 72px !important; }
}
@media (max-width: 640px) {
    .block-container { padding-left: 20px !important; padding-right: 20px !important; }
    .full { margin-left: -20px; margin-right: -20px; padding-left: 20px; padding-right: 20px; }
    .hero-wrap { min-height: calc(100svh - 70px); padding-top: 40px; padding-bottom: 48px; background-position: 70% 40%; }
    .hero-in h1 { font-size: 56px !important; }
    .hero-in p { font-size: 17px; }
    .btn { width: 100%; }
    .stat-strip { grid-template-columns: 1fr 1fr; }
    .home-sec { padding-top: 72px; padding-bottom: 72px; }
    .sec-head { margin-bottom: 40px; }
    .home-sec h2, .closer h2 { font-size: 30px !important; }
    .cards { grid-template-columns: 1fr; }
    /* Phones: coverage cards become a compact two-column list (group and topic only) */
    .coverage .area-grid { grid-template-columns: 1fr 1fr; gap: 10px; }
    .coverage a.area-card { padding: 14px; border-radius: 10px; }
    .coverage a.area-card p, .coverage a.area-card .where, .coverage a.area-card .try { display: none; }
    .coverage a.area-card h3 { font-size: 15px !important; margin: 0; }
    .coverage a.area-card .tag { font-size: 10px; margin-bottom: 6px; }
    .closer { padding-top: 72px; padding-bottom: 72px; }
}
</style>
"""
st.markdown(HOME_STYLE, unsafe_allow_html=True)

# ---- Hero ------------------------------------------------------------------------
st.markdown(
    f"""
    <section class="hero-wrap full" style="background-image: url('{STATIC}/hero-bridge-night.jpg')">
      <div class="hero-in">
        <span class="kicker fade-1">An AI research assistant for Canadian law</span>
        <h1 class="fade-2">THE BRIDGE</h1>
        <p class="fade-3">You deserve justice, we help you get there — bridging the gap between consumers and producers.</p>
        <div class="hero-btns fade-4">
          <a class="btn btn-gold" href="assistant" target="_self">Open the assistant</a>
          <a class="btn btn-ghost" href="#how-it-works" target="_self">See how it works</a>
        </div>
        <div class="hero-stats fade-5">
          <span><strong>{law_count}</strong> laws indexed</span>
          <span><strong>{sections:,}</strong> sections of law searched</span>
        </div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

# ---- Stat strip (real numbers only) ---------------------------------------------
score = (f'<div><b>{result["correct"]}/{result["total"]}</b><span>Test questions right ({result["date"]})</span></div>'
         if result else "")
st.markdown(
    f"""
    <section class="stat-strip full">
      <div><b>{law_count}</b><span>Laws indexed across Canada</span></div>
      <div><b>12</b><span>Provinces and territories</span></div>
      <div><b>Cited</b><span>Every answer, every time</span></div>
      {score}
    </section>
    """,
    unsafe_allow_html=True,
)

# ---- The Consumer Resolution Bot: a big gold band ---------------------------------
def try_pill(text, question):
    return (f'<a class="crb-pill" href="{html.escape("./?ask=" + quote_plus(question) + "&karen=1")}" '
            f'target="_self">{html.escape(text)}</a>')


pills = "".join(try_pill(*p) for p in [
    ("Wrong order", "The restaurant got my order wrong and won't fix it. What can I ask for?"),
    ("Missing delivery items", "My delivery order arrived missing two items. What can I get?"),
    ("Charged twice", "I was charged twice for the same purchase. How do I get the money back?"),
    ("Refused return", "The store won't take back an item that broke after a week. What are my rights?"),
])
st.markdown(
    f"""
    <section class="home-sec crb full" id="consumer-resolution">
      <div>
        <span class="kicker">For everyday disputes with a business</span>
        <h2>The Consumer <em>Resolution</em> Bot</h2>
        <p class="lead">A wrong order, a double charge, a refused return. Find out where you stand under the
          business's own policy and the law, what to ask for, and exactly what to say, calmly and firmly.</p>
        <a class="btn btn-navy" href="./?resolve=1" target="_self">Start a resolution</a>
        <div class="crb-try">{pills}</div>
      </div>
      <div class="crb-steps">
        <div class="crb-step"><b>Where you stand</b><span>What the business's policy and the law say, with the section cited.</span></div>
        <div class="crb-step"><b>What to ask for</b><span>A refund, a replacement, a credit: only what the sources support.</span></div>
        <div class="crb-step"><b>What to say</b><span>Short scripts for the counter, the manager, and a written message you can send.</span></div>
        <div class="crb-step"><b>If that doesn't work</b><span>The formal complaint routes people in your situation can use.</span></div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

# ---- How it works -----------------------------------------------------------------
st.markdown(
    """
    <section class="home-sec" id="how-it-works">
      <div class="sec-head"><span class="kicker">How it works</span>
        <h2>Three steps between a question and a cited answer</h2></div>
      <div class="cards steps-grid">
        <div class="step-card"><div class="step-num">1</div><h3>Ask in plain language</h3>
          <p>Describe the situation the way you'd explain it to a person. No legal terms needed.</p></div>
        <div class="step-card"><div class="step-num">2</div><h3>Retrieval over real sources</h3>
          <p>The assistant searches the statutes and regulations for your province or territory and keeps the
            sections that actually apply, not a general guess.</p></div>
        <div class="step-card"><div class="step-num">3</div><h3>A cited, checkable answer</h3>
          <p>Every answer names the section it came from, so you can check it yourself before you rely on it.</p></div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

# ---- Coverage: every law the data really has ----------------------------------------
def card(title, about, where, question, karen=False, tag=""):
    """One clickable coverage card; clicking opens the chat with its example question."""
    href = "./?ask=" + quote_plus(question) + ("&karen=1" if karen else "")
    return (f'<a class="area-card" href="{html.escape(href)}" target="_self">'
            + (f'<span class="tag">{tag}</span>' if tag else "")
            + f'<h3>{title}</h3><p>{about}</p><span class="where">{html.escape(where)}</span>'
            f'<span class="try">Ask an example</span></a>')


# Ontario: all its laws, in the same groups as the How it works page.
ontario = "".join(
    card(LAWS[law]["topic"], LAWS[law]["about"], law, LAWS[law]["examples"][0], tag=group)
    for group, laws in GROUPS.items() for law in laws if law in LAWS
)
# Every other province and territory: its own laws for most of Ontario's areas (counts read from get_laws.py).
OTHERS = [c for c in PROVINCES if c != "ON"]
EXAMPLE = {"BC": "I live in Vancouver and hurt my back at work. Can I get workers' compensation?",
           "AB": "My condo board in Calgary wants to charge a special levy. Can they do that?",
           "SK": "My landlord in Saskatoon wants a security deposit of two months' rent. Is that allowed?",
           "MB": "My neighbour's dog bit me in Winnipeg. Is the owner responsible?",
           "QC": "I got a speeding ticket in Montreal. How many demerit points will I get?",
           "NB": "How much can a payday lender in New Brunswick charge me?",
           "NS": "I live in Halifax. Can I cancel a contract I signed at my door?",
           "PE": "I got hurt at work in Charlottetown. Can I get workers' compensation?",
           "NL": "My ex and I are separating in St. John's. Who decides where the kids live?",
           "YT": "How do I sue someone in small claims court in Whitehorse?",
           "NT": "Can my employer in Yellowknife make me work without safety training?"}
others = "".join(
    card(PROVINCES[c], ", ".join(g for g in GROUPS if any(x.get("group") == g and x["province"] == c
                                                          for x in PROVINCE_LAWS)).capitalize() + ".",
         f"{sum(x['province'] == c for x in PROVINCE_LAWS)} of its own laws", EXAMPLE.get(c, ""))
    for c in OTHERS
)
national = "".join([
    card("Separation and divorce", "Getting a divorce, parenting orders and child and spousal support under federal law.",
         "Divorce Act", "How long do we have to be separated before we can get a divorce?"),
    card("EI and pensions", "Employment Insurance, Old Age Security and the Canada Pension Plan.",
         "Employment Insurance Act, OAS, CPP", "I quit my job because my boss harassed me. Can I still get EI?"),
    card("Debt and bankruptcy", "Bankruptcy, consumer proposals, interest rates, and unpaid wages when an employer goes under.",
         "Bankruptcy and Insolvency Act, Interest Act", "What is the difference between bankruptcy and a consumer proposal?"),
    card("Tax benefits", "The Canada Child Benefit, the GST/HST credit, the disability tax credit and the Canada Workers Benefit.",
         "Income Tax Act", "Who can claim the disability tax credit?"),
    card("Immigration and citizenship", "Permanent residence, sponsorship, refugee claims and becoming a citizen.",
         "Immigration and Refugee Protection Act, Citizenship Act", "How long do I have to live in Canada before I can apply for citizenship?"),
    card("Criminal law", "Everyday Criminal Code rules, youth justice, cannabis and drugs.",
         "Criminal Code, Youth Criminal Justice Act, Controlled Drugs and Substances Act", "If I call 911 for someone overdosing, can I be charged for having drugs?"),
    card("Flights and phone plans", "Delays, cancellations, lost bags, and cancelling a phone contract.",
         "Air Passenger Protection Regulations, CRTC codes",
         "The airline lost my checked suitcase for more than 21 days. What does it have to pay me?"),
    card("Refunds, the firm way", "The Consumer Resolution Bot: a wrong order or a refused return, with the business's own policy and what to say.",
         "Company policies plus the law", "My DoorDash order arrived missing two items. What can I get?", karen=True),
])
st.markdown(
    f"""
    <section class="home-sec coverage full" id="coverage">
      <div class="sec-head"><span class="kicker">Coverage</span>
        <h2>Built around the law people actually run into</h2>
        <p class="sec-sub">{law_count} laws: {len(LAWS)} in Ontario and {len(PROVINCE_LAWS)} across the other provinces and
          territories, plus {len(FEDERAL_LAWS)} federal laws that apply everywhere, and federal travel and phone rules. Choose one to start with an example question.</p></div>
      <div class="cover-group"><div class="group-title">Ontario <span>{len(LAWS)} laws</span></div>
        <div class="cards area-grid">{ontario}</div></div>
      <div class="cover-group"><div class="group-title">Every other province and territory <span>{len(PROVINCE_LAWS)} laws</span></div>
        <p class="cover-note">Each with its own laws for most of the same areas as Ontario, wherever it has a matching law.</p>
        <div class="cards area-grid">{others}</div></div>
      <div class="cover-group"><div class="group-title">Across Canada <span>{len(FEDERAL_LAWS)} federal laws</span></div>
        <p class="cover-note">Federal laws are searched alongside your province or territory's own laws, and on their own for Nunavut.</p>
        <div class="cards area-grid">{national}</div></div>
    </section>
    """,
    unsafe_allow_html=True,
)

# ---- Accuracy and sources -----------------------------------------------------------
st.markdown(
    """
    <section class="home-sec" id="trust">
      <div class="trust">
        <div><span class="kicker">Accuracy and sources</span>
          <h2>An answer you can check, not one you have to trust blindly</h2>
          <p>Answers are written only from the sections of law that were found. After every answer, The Bridge
            re-reads each section it cited and checks that the section says what the answer claims; if a part goes
            further than the law, you see a warning under the answer that names it. It also answers the same question
            five times: if the answers disagree, you see a low score instead of false confidence.</p>
          <p><a href="how-it-works" target="_self">Read how it's tested</a></p>
        </div>
        <div>
          <div class="feature-card"><span>Every claim cited to source</span><span>✓</span></div>
          <div class="feature-card"><span>Flags low-confidence answers</span><span>✓</span></div>
          <div class="feature-card"><span>Specific to your province or territory, not general legal advice</span><span>✓</span></div>
        </div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

# ---- Closing band ---------------------------------------------------------------------
st.markdown(
    """
    <section class="closer full">
      <h2>Ask your first question in under a minute</h2>
      <p>Free, with no account needed.</p>
      <a class="btn btn-gold" href="assistant" target="_self">Open the assistant</a>
    </section>
    """,
    unsafe_allow_html=True,
)

footer()
