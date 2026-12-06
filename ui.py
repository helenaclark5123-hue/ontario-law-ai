"""Shared look and helpers for every page of the website."""

import json
from datetime import datetime

import streamlit as st

from get_laws import load_saved_laws
from make_chunks import CHUNKS_FILE
from update_laws import STATUS_FILE

# Photos are served from static/ (see .streamlit/config.toml); credits are in
# static/photo_credits.json and shown on the How it works page.
STATIC = "app/static"

# Photos on the home page topic tiles (credits in static/photo_credits.json,
# shown on the How it works page).
TOPIC_PHOTOS = {
    "Renting": "renting.jpg", "Work": "work.jpg", "Buying": "buying.jpg", "Family": "family.jpg",
    "Benefits": "ontario-works.jpg", "Human rights": "human-rights.jpg", "Health": "health-records.jpg",
    "Driving": "driving.jpg",
}
CHAT_PHOTO = "queens-park.jpg"  # the banner at the top of the chat page

# Plain-English topic, short description, photo and example questions per Act.
LAWS = {
    "Residential Tenancies Act, 2006": {
        "topic": "Renting",
        "photo": f"{STATIC}/renting.jpg",
        "about": "Rent increases, evictions, repairs, deposits and your landlord entering your home.",
        "examples": [
            "My landlord is trying to kick me out. What are my rights?",
            "Can my landlord raise my rent whenever they want?",
        ],
    },
    "Employment Standards Act, 2000": {
        "topic": "Work",
        "photo": f"{STATIC}/work.jpg",
        "about": "Hours, breaks, overtime, vacation, sick days, and being fired or laid off.",
        "examples": [
            "My boss wants me to work a 13-hour shift. Is that allowed?",
            "I got fired without warning. Do they owe me anything?",
        ],
    },
    "Consumer Protection Act, 2002": {
        "topic": "Buying things",
        "photo": f"{STATIC}/buying.jpg",
        "about": "Cancelling contracts, door-to-door sales, gym memberships, estimates and refunds.",
        "examples": [
            "Someone sold me something at my door yesterday and I want to cancel.",
            "A mechanic charged me way more than his estimate. What can I do?",
        ],
    },
    "Occupational Health and Safety Act": {
        "topic": "Workplace safety",
        "photo": f"{STATIC}/safety.jpg",
        "about": "Refusing unsafe work, safety training, injuries, and workplace harassment and violence.",
        "examples": [
            "Can I refuse to do a job I think is dangerous?",
            "My manager keeps harassing me at work. What does my employer have to do?",
        ],
    },
    "Highway Traffic Act": {
        "topic": "Driving",
        "photo": f"{STATIC}/driving.jpg",
        "about": "Speeding, licences and suspensions, seatbelts, phones while driving, and collisions.",
        "examples": [
            "What happens if I get caught speeding 50 km/h over the limit?",
            "Is it illegal to hold my phone while I'm stopped at a red light?",
        ],
    },
    "Human Rights Code": {
        "topic": "Human rights",
        "photo": f"{STATIC}/human-rights.jpg",
        "about": "Discrimination and harassment at work, in housing and in services, and accommodating disabilities.",
        "examples": [
            "My landlord won't rent to me because I have kids. Is that legal?",
            "My employer won't adjust my duties for my disability. What are my rights?",
        ],
    },
    "Workplace Safety and Insurance Act, 1997": {
        "topic": "Workplace injuries",
        "photo": f"{STATIC}/injured-worker.jpg",
        "about": "WSIB benefits after a workplace injury, reporting deadlines, lost wages and returning to work.",
        "examples": [
            "I hurt my back at work. Can I get paid while I recover?",
            "How long do I have to report a workplace injury?",
        ],
    },
    "Family Law Act": {
        "topic": "Family law",
        "photo": f"{STATIC}/family.jpg",
        "about": "Splitting property after separation, the family home, spousal support and child support.",
        "examples": [
            "We're separating. Do we split everything 50/50?",
            "How is child support worked out in Ontario?",
        ],
    },
    "Ontario Works Act, 1997": {
        "topic": "Ontario Works",
        "photo": f"{STATIC}/ontario-works.jpg",
        "about": "Financial and employment help for people in need: who qualifies, obligations and appeals.",
        "examples": [
            "Who can get Ontario Works?",
            "My Ontario Works was cut off. Can I appeal?",
        ],
    },
    "Ontario Disability Support Program Act, 1997": {
        "topic": "Disability support",
        "photo": f"{STATIC}/disability.jpg",
        "about": "ODSP income support for people with disabilities: who qualifies, assets and appeals.",
        "examples": [
            "How do I qualify for ODSP?",
            "Can I work part-time and still get ODSP?",
        ],
    },
    "Children's Law Reform Act": {
        "topic": "Custody and parenting",
        "photo": f"{STATIC}/custody.jpg",
        "about": "Decision-making for children, parenting time, where a child lives, and moving with a child.",
        "examples": [
            "We're separating. Who decides where the kids live?",
            "Can my ex move to another city with our child?",
        ],
    },
    "Payday Loans Act, 2008": {
        "topic": "Payday loans",
        "photo": f"{STATIC}/payday.jpg",
        "about": "The cost of borrowing, cancelling a payday loan, and what lenders can't do.",
        "examples": [
            "I took out a payday loan yesterday. Can I still cancel it?",
            "How much can a payday lender charge me?",
        ],
    },
    "Collection and Debt Settlement Services Act": {
        "topic": "Debt collectors",
        "photo": f"{STATIC}/debt.jpg",
        "about": "When and how collection agencies can contact you, and what they're not allowed to do.",
        "examples": [
            "Is a debt collector allowed to call me at work?",
            "A collection agency keeps calling me late at night. Is that allowed?",
        ],
    },
    "Condominium Act, 1998": {
        "topic": "Condos",
        "photo": f"{STATIC}/condos.jpg",
        "about": "Condo fees, the board and owners' meetings, rules, records, and disputes.",
        "examples": [
            "Can my condo board raise my fees?",
            "How do I get a copy of my condo's records?",
        ],
    },
    "Trespass to Property Act": {
        "topic": "Trespassing",
        "photo": f"{STATIC}/trespass.jpg",
        "about": "When you can be told to leave a property, signs, and fines for trespassing.",
        "examples": [
            "Can a store kick me out and ban me?",
            "What's the fine for trespassing in Ontario?",
        ],
    },
    "Liquor Licence and Control Act, 2019": {
        "topic": "Alcohol",
        "photo": f"{STATIC}/alcohol.jpg",
        "about": "The drinking age, where you can drink, and rules for selling and serving alcohol.",
        "examples": [
            "What's the legal drinking age in Ontario?",
            "Can I drink alcohol in a public park?",
        ],
    },
    "Cannabis Control Act, 2017": {
        "topic": "Cannabis",
        "photo": f"{STATIC}/cannabis.jpg",
        "about": "Age limits, where you can carry and use cannabis, and in cars.",
        "examples": [
            "How old do you have to be to buy weed in Ontario?",
            "Can I have cannabis in my car?",
        ],
    },
    'Education Act': {
        "topic": 'School',
        "photo": f"{STATIC}/school.jpg",
        "about": "Suspensions and expulsions, attending school, special education, and parents' rights.",
        "examples": [
            'My son got suspended. Can we appeal?',
            'Until what age do kids have to go to school in Ontario?',
        ],
    },
    'Health Care Consent Act, 1996': {
        "topic": 'Consent to treatment',
        "photo": f"{STATIC}/consent.jpg",
        "about": "Agreeing to or refusing treatment, capacity, and who decides for someone who can't.",
        "examples": [
            'Can a doctor treat me without my consent?',
            "Who makes medical decisions for my mom if she can't?",
        ],
    },
    'Mental Health Act': {
        "topic": 'Mental health',
        "photo": f"{STATIC}/mental-health.jpg",
        "about": "Psychiatric assessment, involuntary admission, and patients' rights to a hearing.",
        "examples": [
            'Can a hospital keep me against my will for mental health?',
            'How long can someone be held for a psychiatric assessment?',
        ],
    },
    'Personal Health Information Protection Act, 2004': {
        "topic": 'Health records',
        "photo": f"{STATIC}/health-records.jpg",
        "about": 'Getting your medical records, correcting them, and who can see your health information.',
        "examples": [
            'How do I get a copy of my medical records?',
            'Can my doctor share my health information without asking me?',
        ],
    },
    'Provincial Offences Act': {
        "topic": 'Tickets and fines',
        "photo": f"{STATIC}/tickets.jpg",
        "about": 'Fighting a ticket, deadlines to respond, trials, and paying fines.',
        "examples": [
            'I got a ticket. How do I fight it?',
            "What happens if I don't pay a ticket?",
        ],
    },
    'Courts of Justice Act': {
        "topic": 'Small claims court',
        "photo": f"{STATIC}/small-claims.jpg",
        "about": 'The courts of Ontario, small claims court and its money limit, and interest on judgments.',
        "examples": [
            'How much can I sue for in small claims court?',
            'Someone owes me $5,000. Which court do I go to?',
        ],
    },
    "Dog Owners' Liability Act": {
        "topic": 'Dog bites',
        "photo": f"{STATIC}/dogs.jpg",
        "about": 'Who is responsible when a dog bites or attacks, and court orders about dangerous dogs.',
        "examples": [
            "My neighbour's dog bit me. Is the owner responsible?",
            'What can happen to a dog that attacks someone?',
        ],
    },
    'Smoke-Free Ontario Act, 2017': {
        "topic": 'Smoking and vaping',
        "photo": f"{STATIC}/smoking.jpg",
        "about": 'The age to buy tobacco and vapes, and where smoking and vaping are banned.',
        "examples": [
            'How old do you have to be to buy a vape in Ontario?',
            'Can I smoke on a restaurant patio?',
        ],
    },
    'Child, Youth and Family Services Act, 2017': {
        "topic": 'Child protection',
        "photo": f"{STATIC}/child-protection.jpg",
        "about": "When children's aid can step in, a child's rights in care, and youth services.",
        "examples": [
            "When can children's aid take a child from their home?",
            'Do I have to report it if I think a child is being abused?',
        ],
    },
    'Fixing Long-Term Care Act, 2021': {
        "topic": 'Long-term care',
        "photo": f"{STATIC}/long-term-care.jpg",
        "about": "Residents' rights in long-term care homes, care standards, and making complaints.",
        "examples": [
            'What rights does my grandmother have in a long-term care home?',
            'How do I complain about care in a nursing home?',
        ],
    },
}

# Topic groups for the tabs on the Home and How it works pages.
GROUPS = {
    "Housing": ["Residential Tenancies Act, 2006", "Condominium Act, 1998", "Trespass to Property Act"],
    "Work": ["Employment Standards Act, 2000", "Occupational Health and Safety Act", "Workplace Safety and Insurance Act, 1997"],
    "Money": ["Consumer Protection Act, 2002", "Payday Loans Act, 2008", "Collection and Debt Settlement Services Act"],
    "Family": ["Family Law Act", "Children's Law Reform Act", "Child, Youth and Family Services Act, 2017"],
    "Health": ["Health Care Consent Act, 1996", "Mental Health Act", "Personal Health Information Protection Act, 2004",
               "Fixing Long-Term Care Act, 2021"],
    "Benefits": ["Ontario Works Act, 1997", "Ontario Disability Support Program Act, 1997"],
    "Rights and school": ["Human Rights Code", "Education Act"],
    "Driving and court": ["Highway Traffic Act", "Provincial Offences Act", "Courts of Justice Act"],
    "Everyday rules": ["Liquor Licence and Control Act, 2019", "Cannabis Control Act, 2017", "Smoke-Free Ontario Act, 2017",
                       "Dog Owners' Liability Act"],
}

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&family=Inter:wght@400;500;600&display=swap');

:root {
    --bg: #FBFAF7; --panel: #FFFFFF; --panel-2: #F3F1EC; --line: #E7E3DA; --line-2: #D9D3C7;
    --text: #1C2430; --soft: #454E5C; --muted: #646C79; --red: #9E1B13; --red-soft: #9E1B13; --ink: #0F1724;
    --shadow: 0 1px 2px rgba(15,23,36,.04), 0 6px 18px rgba(15,23,36,.04);
    --shadow-lg: 0 1px 2px rgba(15,23,36,.05), 0 16px 40px rgba(15,23,36,.07);
    --display: 'Instrument Serif', 'Source Serif 4', Georgia, serif;
}
html, body, [class*="css"], .stMarkdown, .stTextInput input, button, textarea {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}
h1, h2, .serif { font-family: var(--display) !important; font-weight: 400 !important; letter-spacing: -0.01em; color: var(--ink); }
h3, h4 { font-family: 'Inter', sans-serif !important; font-weight: 600 !important; letter-spacing: -0.01em; color: var(--ink); }
h3 { font-size: 1.45rem !important; margin-top: .4rem !important; }
.block-container { padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1040px; }
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], #MainMenu { display: none; }
a { color: var(--red-soft) !important; text-decoration: none; }
a:hover { text-decoration: underline; }
p, li { color: var(--soft); }
button p { color: inherit !important; }  /* button words take the button's colour */
b, strong { color: var(--ink); font-weight: 600; }

/* Page background: white with soft shading at the top */
[data-testid="stApp"] { background: var(--bg) !important; }

/* Top bar */
header[data-testid="stHeader"] { background: rgba(251,250,247,.9); backdrop-filter: blur(8px);
                                  border-bottom: 1px solid var(--line); }
[data-testid="stLogo"] { height: 2.1rem; }

/* Buttons */
.stButton button, .stDownloadButton button, .stFormSubmitButton button, .stLinkButton a {
    border-radius: 10px; font-weight: 500; transition: border-color .15s, background .15s;
}
.stButton button[kind="secondary"], .stFormSubmitButton button[kind="secondary"] {
    background: var(--panel); border: 1px solid var(--line-2);
}
.stButton button[kind="secondary"]:hover { border-color: var(--red-soft); color: var(--ink); }

.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background: var(--ink) !important; border-color: var(--ink) !important; color: #FFFFFF !important; letter-spacing: .01em; }
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primary"]:hover { background: #26324A !important; }

/* Labels and headings */
.eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: .72rem; font-weight: 600;
           color: var(--red-soft); margin-bottom: .55rem; }
.section-title { font-size: 2rem !important; margin: 0 0 .4rem; padding: 0; }
.section-lead { color: var(--muted); font-size: 1.02rem; max-width: 640px; margin: 0 0 1.6rem; line-height: 1.6; }
.center { text-align: center; }
.center .section-lead { margin-left: auto; margin-right: auto; }
.muted { color: var(--muted); }

/* Home: centered hero */
.hero { text-align: center; padding: 3.2rem 1rem 1.4rem; margin: 0 auto; max-width: 820px;
        background: none; }
.badge { display: inline-flex; align-items: center; gap: .5rem; border: 1px solid var(--line-2);
         background: var(--panel); border-radius: 999px; padding: .32rem .85rem; font-size: .8rem;
         color: var(--soft); margin-bottom: 1.6rem; }
.badge .live { width: .45rem; height: .45rem; border-radius: 50%; background: var(--red); }
.hero h1 { font-size: 3.4rem !important; line-height: 1.06; margin: 0 0 1.1rem; padding: 0; }
.hero p.lead { font-size: 1.15rem; color: var(--soft); line-height: 1.6; margin: 0 auto; max-width: 640px; }

/* Home: the ask box */
.st-key-ask-box { max-width: 760px; margin: 0 auto; }
.st-key-ask-box [data-testid="stForm"] { background: var(--panel); border: 1px solid var(--line-2);
    border-radius: 10px; padding: .9rem 1rem .8rem; box-shadow: var(--shadow-lg); border-color: var(--line) !important; }
.st-key-ask-box textarea { background: transparent !important; font-size: 1.02rem; }
.st-key-ask-box [data-baseweb="textarea"] { background: transparent !important; border: 0 !important; }
.trust { display: flex; justify-content: center; flex-wrap: wrap; gap: .4rem 1.4rem; color: var(--muted);
         font-size: .84rem; margin: 1rem 0 .4rem; }
.trust span::before { content: ""; display: inline-block; width: .38rem; height: .38rem; border-radius: 50%;
                      background: var(--red); margin-right: .5rem; vertical-align: middle; }
/* Suggestion pills */
[class*="st-key-pills"] .stButton button { border-radius: 999px; font-size: .86rem; padding: .3rem .9rem;
    min-height: 0; background: transparent; border: 1px solid var(--line-2); color: var(--soft); }
[class*="st-key-pills"] .stButton button:hover { border-color: var(--red-soft); color: var(--ink); }

/* Feature cards */
.features { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
.feature { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 1.3rem 1.25rem; }
.feature .icon { width: 2.3rem; height: 2.3rem; border-radius: 10px; display: flex; align-items: center;
                 justify-content: center; background: rgba(213,43,30,.12); color: var(--red-soft);
                 font-family: 'Material Symbols Rounded'; font-size: 1.3rem; margin-bottom: .9rem; }
.feature b { display: block; color: var(--ink); font-size: 1rem; margin-bottom: .35rem; }
.feature span { color: var(--muted); font-size: .9rem; line-height: 1.55; }

/* Page header (How it works) */
.page-hero { padding: 2.6rem 0 1.6rem; margin-bottom: 1.4rem; border-bottom: 1px solid var(--line); }
.page-hero h1 { font-size: 2.7rem !important; margin: 0 0 .7rem; padding: 0; max-width: 760px; line-height: 1.1; }
.page-hero p { color: var(--soft); font-size: 1.08rem; max-width: 660px; margin: 0; line-height: 1.6; }

/* Numbers strip */
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--line);
         border: 1px solid var(--line); border-radius: 10px; overflow: hidden; margin: 0; }
.stat { background: var(--panel); padding: 1.15rem 1.3rem; }
.stat b { display: block; font-family: var(--display); font-weight: 400; font-size: 1.5rem; color: var(--ink); }
.stat span { font-size: .84rem; color: var(--muted); }

/* Cards (bordered containers named "card-...") */
[class*="st-key-card-"] { background: var(--panel); box-shadow: var(--shadow); border-color: var(--line) !important;
                          border-radius: 10px !important; padding: 1.1rem 1.2rem .9rem !important; }
[class*="st-key-card-"]:hover { border-color: var(--line-2) !important; }
.card-title { font-family: var(--display); font-weight: 400; font-size: 1.2rem; font-weight: 700; color: var(--ink); }
.card-law { font-size: .76rem; color: var(--muted); font-weight: 500; margin: .15rem 0 .55rem; }
.card-text { font-size: .9rem; color: var(--soft); line-height: 1.55; }
/* Example questions inside cards look like links */
[class*="st-key-card-"] [data-testid="stBaseButton-tertiary"] {
    justify-content: flex-start; text-align: left; color: var(--red-soft); padding: .15rem 0; min-height: 0;
}
[class*="st-key-card-"] [data-testid="stBaseButton-tertiary"] p { text-align: left; font-size: .87rem; color: inherit; }
[class*="st-key-card-"] [data-testid="stBaseButton-tertiary"]:hover { color: var(--ink); }

/* Numbered steps */
.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.step { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 1.35rem; }
.step-num { font-size: .78rem; font-weight: 600; letter-spacing: .12em; color: var(--red-soft); margin-bottom: .6rem; }
.step b { display: block; color: var(--ink); margin-bottom: .35rem; }
.step span { font-size: .9rem; color: var(--muted); line-height: 1.55; }

/* Closing call to action */
.st-key-cta-box { background: var(--panel); box-shadow: var(--shadow); border: 1px solid var(--line); border-radius: 12px;
                  padding: 2.4rem 1.5rem 2rem; }
.cta { text-align: center; }
.cta h2 { font-size: 1.9rem !important; margin: 0 0 .5rem; padding: 0; }
.cta p { color: var(--muted); margin: 0 auto; max-width: 560px; }

/* Tabs */
[data-baseweb="tab-list"] { gap: .2rem; border-bottom: 1px solid var(--line); }
[data-baseweb="tab"] p { font-size: .9rem; }

/* Chat: like Claude, the assistant writes on the page itself, your messages
   sit in a rounded bubble on the right, and there are no avatars. */
[data-testid="stChatMessage"] { background: transparent; border: 0; padding: .4rem 0; gap: 0; }
[data-testid^="stChatMessageAvatar"] { display: none; }
[data-testid="stChatMessage"]:has(.user-msg) {
    background: #EEF2F8; border: 1px solid var(--line-2); border-radius: 12px 12px 4px 12px;
    padding: .65rem 1.05rem; width: fit-content; max-width: 80%; margin: 1.4rem 0 .6rem auto;
}
[data-testid="stChatMessage"]:has(.user-msg) p { margin: 0; color: var(--ink); }
[data-testid="stChatMessageContent"] { line-height: 1.72; }
[data-testid="stChatMessageContent"] p, [data-testid="stChatMessageContent"] li { color: var(--text); }
[data-testid="stChatInput"] { border-radius: 10px; }
[data-testid="stExpander"] details { border-color: var(--line) !important; border-radius: 12px !important;
                                      background: var(--panel); }
[data-testid="stExpander"] summary p { font-size: .9rem; color: var(--soft); }
.file-chips { display: flex; flex-wrap: wrap; gap: .4rem; margin-top: .5rem; justify-content: flex-end; }
.file-chip { background: #FFFFFF; border: 1px solid var(--line-2); border-radius: 10px;
             padding: .25rem .65rem; font-size: .8rem; color: var(--soft); border-left: 3px solid var(--red); }
/* While it works: a pulsing red dot and the current step */
.thinking { display: flex; align-items: center; gap: .6rem; color: var(--muted); font-size: .92rem;
            padding: .3rem 0; animation: fade 1.6s ease-in-out infinite; }
.thinking .dot { width: .55rem; height: .55rem; border-radius: 50%; background: var(--red);
                 animation: pulse 1.2s ease-in-out infinite; }
@keyframes pulse { 0%, 100% { transform: scale(.7); opacity: .5; } 50% { transform: scale(1.15); opacity: 1; } }
@keyframes fade { 0%, 100% { opacity: .75; } 50% { opacity: 1; } }
/* Don't grey out the page while an answer is being written */
[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
.mode-tag { display: inline-block; font-size: .72rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
            color: var(--red-soft); border: 1px solid rgba(239,142,133,.4); border-radius: 999px; padding: .12rem .6rem;
            margin-bottom: .5rem; }
.st-key-karen-box { background: var(--panel-2); box-shadow: none;
                   border: 1px solid var(--line); border-radius: 12px; padding: 1.8rem 1.9rem; }
.st-key-karen-row { margin: -.2rem 0 1rem; }
.searched { color: var(--muted); font-size: .8rem; font-style: italic; margin: 0 0 .5rem; }
.law-title { font-weight: 600; color: var(--ink); margin-top: .6rem; }
.chat-head { text-align: center; padding: 2.2rem 0 .6rem; }
.chat-head h2 { font-size: 2.3rem !important; margin: 0 0 .5rem; padding: 0; }
.chat-head p { color: var(--muted); font-size: .95rem; margin: 0; }

/* Ready-to-copy messages wrap instead of running off the side */
[data-testid="stCode"] pre, [data-testid="stCode"] code { white-space: pre-wrap !important; word-break: break-word; }

/* Footer */
.footer { margin-top: 3.5rem; padding-top: 1.3rem; border-top: 1px solid var(--line);
          color: var(--muted); font-size: .8rem; line-height: 1.65; }
.footer b { color: var(--soft); }

/* Captions use the brighter grey (Streamlit's default is too faint on navy) */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted) !important; }

/* Material icons inside our own HTML */
.mi { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; line-height: 1;
      letter-spacing: normal; text-transform: none; white-space: nowrap; direction: ltr;
      -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga'; -webkit-font-smoothing: antialiased; }
.icon-chip { width: 2.4rem; height: 2.4rem; border-radius: 11px; display: inline-flex; align-items: center;
             justify-content: center; background: transparent; border: 1px solid var(--line-2); color: var(--ink); font-size: 1.3rem; }

/* Sections: short headline + one line, lots of space between */
.sec { text-align: center; margin: 4.2rem 0 1.6rem; }
.sec h2 { font-size: 2rem !important; margin: 0 0 .45rem; padding: 0; }
.sec p { color: var(--muted); margin: 0 auto; max-width: 560px; font-size: 1.02rem; }

/* Three steps with icons */
.flow { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.flow > div { background: var(--panel); box-shadow: var(--shadow); border: 1px solid var(--line); border-radius: 10px; padding: 1.4rem;
              display: flex; flex-direction: column; gap: .8rem; }
.flow b { color: var(--ink); font-size: 1.02rem; }
.flow span { color: var(--muted); font-size: .92rem; line-height: 1.5; }

/* Product preview: a crisp mock of a real answer */
.preview { max-width: 720px; margin: 0 auto; background: var(--panel); border: 1px solid var(--line-2);
           border-radius: 12px; padding: 1.4rem 1.5rem 1.2rem; box-shadow: var(--shadow-lg); }
.preview .bar { display: flex; gap: .4rem; margin-bottom: 1.1rem; }
.preview .bar i { width: .6rem; height: .6rem; border-radius: 50%; background: var(--line-2); display: block; }
.preview .q { margin-left: auto; width: fit-content; max-width: 80%; background: #EEF2F8; border: 1px solid var(--line-2);
              border-radius: 10px 10px 3px 10px; padding: .55rem .9rem; color: var(--ink); font-size: .95rem; }
.preview .a { color: var(--text); font-size: .95rem; line-height: 1.65; margin: 1rem 0 .8rem; }
.cite { display: inline-flex; align-items: center; gap: .35rem; font-size: .78rem; color: var(--soft);
        background: var(--panel-2); border: 1px solid var(--line-2); border-radius: 999px; padding: .18rem .65rem; }
.cite .mi { font-size: .95rem; color: var(--red-soft); }
.preview .note { color: var(--muted); font-size: .76rem; margin-top: .9rem; }

/* Topic tiles: icon + title buttons in an even grid */
.st-key-tiles { display: grid !important; grid-template-columns: repeat(4, 1fr); gap: .8rem; }
.st-key-tiles > div, .st-key-tiles [data-testid="stElementContainer"], .st-key-tiles .stButton,
.st-key-tiles .stButton button { width: 100% !important; }
.st-key-tiles .stButton button { min-height: 5.6rem; flex-direction: column; gap: .45rem; border-radius: 10px;
    background: var(--panel); border: 1px solid var(--line); font-size: .98rem; color: var(--ink); }
.st-key-tiles .stButton button:hover { border-color: var(--red-soft); background: var(--panel-2); }
.st-key-tiles .stButton button span[data-testid="stIconMaterial"] { font-size: 1.6rem; color: var(--red-soft); }

/* Photo tiles: a photo per topic with the title in white at the bottom */
.st-key-tiles .stButton button { min-height: 9.5rem !important; background-size: cover !important;
    background-color: #2A3140 !important; background-blend-mode: luminosity; filter: contrast(1.05);
    background-position: center !important; border: 0 !important; justify-content: flex-end !important;
    align-items: flex-start !important; padding: 1rem 1.1rem !important; box-shadow: var(--shadow);
    transition: transform .15s, box-shadow .15s; }
.st-key-tiles .stButton button p, .st-key-tiles .stButton button:hover p { color: #FFFFFF !important; font-weight: 600; font-size: 1.05rem;
    text-shadow: 0 1px 3px rgba(0,0,0,.35); font-family: var(--display); font-weight: 400; font-size: 1.45rem !important; }
.st-key-tiles .stButton button:hover { transform: translateY(-2px); box-shadow: var(--shadow-lg); background-blend-mode: normal; }

/* Hero: left-aligned words, bridge illustration on the right */
.hero.hero-left { text-align: left; padding: 2.2rem 0 1.2rem; margin: 0; max-width: none; }
.hero.hero-left p.lead { margin: 0; }
.hero.hero-left h1 { font-size: 2.85rem !important; }
.hero-art { width: 100%; border-radius: 14px; box-shadow: var(--shadow-lg); display: block; }
.trust.trust-left { justify-content: flex-start; }
.st-key-ask-box { max-width: none !important; margin: 0 !important; }

/* Home hero: the bridge as a big background, the name and headline in front */
.hero-banner { position: relative; overflow: visible; background-size: 112% auto; background-repeat: no-repeat;
               background-position: center bottom; min-height: 660px; border-bottom: 1px solid var(--line);
               display: flex; align-items: flex-start; justify-content: center; padding: 3.6rem 1.5rem 0;
               margin: .4rem 0 0; }
.hero-words { text-align: center; max-width: 820px; }
.hero-name { font-family: var(--display); font-weight: 400; color: var(--ink); font-size: 6.4rem; line-height: .95;
             letter-spacing: -0.02em; margin-bottom: 1.1rem; }
.hero-kicker { text-transform: uppercase; letter-spacing: .28em; font-size: .7rem; font-weight: 600; color: var(--muted);
               margin-bottom: 1.4rem; }
.hero-words h1 { font-size: 2.3rem !important; line-height: 1.15; margin: 0 0 .9rem; padding: 0; color: var(--ink); }
.hero-words h1 em { font-style: italic; color: var(--red); }
.hero-words .lead { font-size: 1.12rem; color: var(--soft); margin: 0 auto; max-width: 560px; }
/* the ask box overlaps the bottom of the banner */
.st-key-ask-box { max-width: 760px !important; margin: -3.2rem auto 0 !important; position: relative; z-index: 2; }

/* Chat page banner photo */
.chat-banner { background-color: #2A3140; background-blend-mode: luminosity; height: 150px; border-radius: 12px; background-size: cover; background-position: center 40%;
               box-shadow: var(--shadow); margin: .4rem 0 .2rem; }

/* Trust tiles */
.trust-tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
.trust-tiles > div { background: var(--panel); box-shadow: var(--shadow); border: 1px solid var(--line); border-radius: 10px; padding: 1.3rem; }
.trust-tiles b { display: block; font-family: var(--display); font-weight: 400; font-size: 1.7rem; color: var(--ink); }
.trust-tiles span { color: var(--muted); font-size: .88rem; }
.trust-tiles b.mi { font-family: 'Material Symbols Rounded' !important; font-size: 1.9rem; margin-bottom: .2rem; }
.trust-tiles a { font-size: .88rem; }

/* Small buttons under each answer, in one row */
[class*="st-key-actions-"] .stButton button, [class*="st-key-actions-"] [data-testid="stPopover"] button {
    min-height: 0; padding: .28rem .75rem; font-size: .82rem; border-radius: 999px; background: transparent;
    border: 1px solid var(--line-2); color: var(--soft); }
[class*="st-key-actions-"] .stButton button:hover, [class*="st-key-actions-"] [data-testid="stPopover"] button:hover {
    border-color: var(--red-soft); color: var(--ink); }
[class*="st-key-actions-"] p { font-size: .82rem; }
.st-key-lawyer-box { background: var(--panel); box-shadow: var(--shadow); border-color: var(--line) !important; border-radius: 10px !important; }
.footer.compact { margin-top: 2rem; font-size: .78rem; }
.footer details { margin-top: .3rem; } .footer summary { cursor: pointer; color: var(--soft); }

/* Free legal help: an even grid of cards */
.help-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.help-grid > div { background: var(--panel); box-shadow: var(--shadow); border: 1px solid var(--line); border-radius: 10px; padding: 1.1rem 1.2rem;
                   display: flex; flex-direction: column; gap: .4rem; }
.help-grid b { color: var(--red-soft); } .help-grid span { color: var(--soft); font-size: .9rem; line-height: 1.5; }
.help-grid .phone { color: var(--ink); font-weight: 500; margin-top: auto; }

/* Footer links */
.foot-links { display: flex; flex-wrap: wrap; gap: .3rem 1.2rem; margin: .5rem 0 .6rem; }
.foot-links a { color: var(--soft) !important; }

/* Phones */
@media (max-width: 640px) {
    .hero { padding: 2rem .2rem 1rem; }
    .hero h1, .hero.hero-left h1 { font-size: 2.2rem !important; }
    .hero-banner { min-height: 540px; padding-top: 2.2rem; background-size: auto 220px; background-position: 50% bottom; }
    .hero-kicker { letter-spacing: .16em; font-size: .64rem; }
    .st-key-ask-box { margin-top: -1.2rem !important; }
    .hero-name { font-size: 4rem; }
    .hero-words h1 { font-size: 1.7rem !important; }
    .hero-words .lead { font-size: 1rem; }
    .hero.hero-left { padding-top: 1rem; }
    .hero p.lead { font-size: 1.02rem; }
    .page-hero h1 { font-size: 2rem !important; }
    .features { grid-template-columns: 1fr; }
    .flow, .trust-tiles, .help-grid { grid-template-columns: 1fr !important; }
    .st-key-tiles { grid-template-columns: repeat(2, 1fr); }
    .sec { margin-top: 3rem; }
    .sec h2 { font-size: 1.6rem !important; }
    .stButton button, .stFormSubmitButton button { width: 100%; }
    .stats { grid-template-columns: repeat(2, 1fr); }
    .steps { grid-template-columns: 1fr; }
    .section-title { font-size: 1.6rem !important; }
    .block-container { padding-top: 2.4rem; }
}
@media (min-width: 641px) and (max-width: 960px) {
    .features { grid-template-columns: repeat(2, 1fr); }
    .trust-tiles, .help-grid { grid-template-columns: repeat(2, 1fr) !important; }
}
</style>
"""


# What visitors see when something goes wrong. The real error goes to the app's
# log (Streamlit Cloud: Manage app > logs; on my computer: the terminal).
TROUBLE = "The Bridge is having trouble answering right now. Please try again in a minute."


def log_error(where, error):
    """Write the real error to the app's log, never to the page."""
    import logging
    logging.getLogger("the_bridge").error("%s: %s: %s", where, type(error).__name__, error)


def is_admin():
    """True only with ?admin in the address and the right password (ADMIN_PASSWORD in
    Streamlit Secrets). With no ADMIN_PASSWORD set, nobody is an admin on the website;
    run update_laws.py on your computer instead."""
    if "admin" not in st.query_params:
        return False
    try:
        password = st.secrets.get("ADMIN_PASSWORD")
    except Exception:  # no secrets file on my computer
        password = None
    if not password:
        return False
    if st.session_state.get("admin_ok"):
        return True
    entered = st.text_input("Admin password", type="password", key="admin_pw")
    if entered and entered == password:
        st.session_state["admin_ok"] = True
        return True
    return False



# Karen Mode: the chat page switches to a loud, neon look while Karen Mode is on.
# Colours checked for contrast on the near-black background (all 5.2:1 or better).
KAREN_STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&display=swap');
:root { --k-bg: #0B0A10; --k-card: #16141F; --k-line: #2A2638; --k-pink: #FF2E7E; --k-cyan: #2EF2E6;
        --k-yellow: #FFE14D; --k-text: #C9C6D6; --k-muted: #A29EB3; }
[data-testid="stApp"] { background:
    radial-gradient(circle at 12% 0%, rgba(255,46,126,.24), transparent 38%),
    radial-gradient(circle at 88% 8%, rgba(46,242,230,.18), transparent 40%), var(--k-bg) !important; }
header[data-testid="stHeader"] { background: rgba(11,10,16,.85) !important; border-bottom: 1px solid var(--k-line) !important; }
header[data-testid="stHeader"] a, header[data-testid="stHeader"] span, header[data-testid="stHeader"] p { color: #FFFFFF !important; }
[data-testid="stLogo"], [data-testid*="Logo"] img, header img { filter: invert(1) hue-rotate(180deg) brightness(1.3); }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }
p, li, [data-testid="stChatMessageContent"] p, [data-testid="stChatMessageContent"] li { color: var(--k-text) !important; }
h1, h2, h3, h4, b, strong, label, [data-testid="stWidgetLabel"] p { color: #FFFFFF !important; }
a { color: var(--k-cyan) !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .footer, .searched { color: var(--k-muted) !important; }
.footer { border-top-color: var(--k-line) !important; } .footer b { color: #FFFFFF !important; }
/* Buttons: stickers */
.stButton button, .stFormSubmitButton button, [data-testid="stPopover"] button, .stDownloadButton button {
    background: var(--k-card) !important; color: #FFFFFF !important; border: 1px solid var(--k-line) !important; }
.stButton button:hover, [data-testid="stPopover"] button:hover { border-color: var(--k-pink) !important;
    box-shadow: 0 0 0 1px var(--k-pink), 0 0 18px rgba(255,46,126,.35) !important; }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background: linear-gradient(90deg, var(--k-pink), var(--k-yellow)) !important; color: #0B0A10 !important;
    border: 0 !important; font-weight: 700 !important; }
[class*="st-key-pills"] .stButton button { background: var(--k-card) !important; color: #FFFFFF !important;
    border: 2px solid var(--k-pink) !important; box-shadow: 4px 4px 0 var(--k-cyan) !important; font-weight: 600;
    border-radius: 12px !important; transform: rotate(-1.2deg); transition: transform .12s; }
[class*="st-key-pills"] .stButton:nth-child(even) button { border-color: var(--k-cyan) !important;
    box-shadow: 4px 4px 0 var(--k-pink) !important; transform: rotate(1.2deg); }
[class*="st-key-pills"] .stButton button:hover { transform: rotate(0) scale(1.04); }
/* Chat */
[data-testid="stChatMessage"]:has(.user-msg) { background: var(--k-card) !important; border: 1px solid var(--k-pink) !important;
    box-shadow: 0 0 22px rgba(255,46,126,.25); }
[data-testid="stChatMessage"]:has(.user-msg) p { color: #FFFFFF !important; }
[data-testid="stChatInput"], [data-testid="stChatInput"] > div { background: var(--k-card) !important;
    border: 1px solid var(--k-pink) !important; box-shadow: 0 0 24px rgba(255,46,126,.25); }
[data-testid="stChatInput"] textarea { color: #FFFFFF !important; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--k-muted) !important; }
[data-testid="stExpander"] details { background: var(--k-card) !important; border-color: var(--k-line) !important; }
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span { color: #FFFFFF !important; }
[data-testid="stCode"] pre, pre { background: #0F0E16 !important; border: 1px solid var(--k-cyan) !important;
    box-shadow: 0 0 18px rgba(46,242,230,.18); border-radius: 12px !important; }
[data-testid="stCode"] code, pre code { color: #FFFFFF !important; }
[class*="st-key-pro-"], [class*="st-key-danger-"], .st-key-lawyer-box, [data-testid="stPopoverBody"] {
    background: var(--k-card) !important; border-color: var(--k-line) !important; }
.mode-tag { background: var(--k-pink) !important; color: #0B0A10 !important; border: 0 !important; font-weight: 800; }
.thinking .dot { background: var(--k-pink) !important; box-shadow: 0 0 12px var(--k-pink); }
.thinking { color: var(--k-text) !important; }
/* The Karen Mode title */
.k-head { text-align: center; padding: 2rem 0 .4rem; }
.k-title { font-family: 'Anton', 'Impact', sans-serif; text-transform: uppercase; color: #FFFFFF; font-size: 5.4rem;
    line-height: .95; letter-spacing: .02em; text-shadow: -3px 0 var(--k-pink), 3px 0 var(--k-cyan);
    animation: k-glitch 3.2s infinite; }
.k-sub { color: #FFFFFF; font-size: 1.15rem; font-weight: 600; margin: .9rem 0 1.1rem; }
.k-sub span { color: var(--k-yellow); }
.k-stickers { display: flex; justify-content: center; flex-wrap: wrap; gap: .6rem; margin-bottom: 1.2rem; }
.k-sticker { font-weight: 800; font-size: .82rem; text-transform: uppercase; letter-spacing: .06em; color: #0B0A10;
    padding: .38rem .8rem; border-radius: 8px; transform: rotate(-2deg); }
.k-sticker:nth-child(1) { background: var(--k-pink); } .k-sticker:nth-child(2) { background: var(--k-cyan); transform: rotate(1.5deg); }
.k-sticker:nth-child(3) { background: var(--k-yellow); transform: rotate(-1deg); }
@keyframes k-glitch {
  0%, 88%, 100% { transform: none; text-shadow: -3px 0 var(--k-pink), 3px 0 var(--k-cyan); }
  90% { transform: translate(-2px, 1px) skewX(-4deg); text-shadow: -6px 0 var(--k-pink), 5px 0 var(--k-cyan); }
  93% { transform: translate(2px, -1px); text-shadow: 5px 0 var(--k-pink), -6px 0 var(--k-cyan); }
  96% { transform: none; }
}
@media (prefers-reduced-motion: reduce) { .k-title { animation: none; } }
@media (max-width: 640px) { .k-title { font-size: 3.6rem; } }
</style>
"""



# The big Karen Mode section on the home page: the same neon look, kept inside its own box.
KAREN_BAND_STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&display=swap');
.st-key-karen-hero { background:
    radial-gradient(circle at 10% 0%, rgba(255,46,126,.32), transparent 45%),
    radial-gradient(circle at 95% 100%, rgba(46,242,230,.24), transparent 45%), #0B0A10;
    border-radius: 16px; padding: 3rem 2.4rem 2.4rem !important; margin-top: 3.4rem; box-shadow: 0 24px 60px rgba(11,10,16,.28);
    overflow: hidden; }
.st-key-karen-hero p, .st-key-karen-hero li { color: #C9C6D6; }
.kb-tag { display: inline-block; background: #FFE14D; color: #0B0A10; font-weight: 800; font-size: .72rem;
    letter-spacing: .12em; text-transform: uppercase; padding: .3rem .7rem; border-radius: 6px; transform: rotate(-2deg); }
.kb-title { font-family: 'Anton', 'Impact', sans-serif; text-transform: uppercase; color: #FFFFFF; font-size: 6rem;
    line-height: .92; letter-spacing: .02em; margin: .9rem 0 .7rem;
    text-shadow: -4px 0 #FF2E7E, 4px 0 #2EF2E6; animation: kb-glitch 3.4s infinite; }
.kb-sub { color: #FFFFFF; font-size: 1.3rem; font-weight: 700; margin: 0 0 1.6rem; }
.kb-sub span { color: #FFE14D; }
.kb-grid { display: grid; grid-template-columns: 1fr 1.15fr; gap: 1.4rem; align-items: start; }
.kb-steps { display: flex; flex-direction: column; gap: .7rem; }
.kb-step { display: flex; gap: .9rem; align-items: center; background: #16141F; border: 1px solid #2A2638;
    border-radius: 12px; padding: .85rem 1rem; }
.kb-step b { color: #FFFFFF; display: block; font-size: 1rem; }
.kb-step span { color: #A29EB3; font-size: .86rem; }
.kb-num { font-family: 'Anton', sans-serif; font-size: 1.7rem; line-height: 1; width: 2.6rem; height: 2.6rem; flex: none;
    display: flex; align-items: center; justify-content: center; border-radius: 10px; color: #0B0A10; }
.kb-step:nth-child(1) .kb-num { background: #FF2E7E; } .kb-step:nth-child(2) .kb-num { background: #2EF2E6; }
.kb-step:nth-child(3) .kb-num { background: #FFE14D; }
.kb-msg { background: #16141F; border: 1px solid #2EF2E6; border-radius: 14px; padding: 1.1rem 1.2rem;
    box-shadow: 0 0 28px rgba(46,242,230,.18); }
.kb-msg .kb-label { font-size: .72rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #2EF2E6;
    margin-bottom: .6rem; }
.kb-msg p { color: #FFFFFF !important; font-size: .98rem; line-height: 1.6; margin: 0; }
.kb-msg .kb-note { color: #A29EB3 !important; font-size: .76rem; margin-top: .8rem; }
.st-key-karen-hero .stButton button { background: linear-gradient(90deg, #FF2E7E, #FFE14D) !important; color: #0B0A10 !important;
    border: 0 !important; font-weight: 800 !important; font-size: 1.05rem !important; min-height: 3.2rem;
    box-shadow: 5px 5px 0 #2EF2E6; transition: transform .12s, box-shadow .12s; }
.st-key-karen-hero .stButton button:hover { transform: translate(-2px, -2px); box-shadow: 7px 7px 0 #2EF2E6; }
.st-key-karen-hero .stButton button p { color: #0B0A10 !important; }
@keyframes kb-glitch {
  0%, 88%, 100% { transform: none; text-shadow: -4px 0 #FF2E7E, 4px 0 #2EF2E6; }
  90% { transform: translate(-3px, 1px) skewX(-5deg); text-shadow: -8px 0 #FF2E7E, 6px 0 #2EF2E6; }
  93% { transform: translate(3px, -1px); text-shadow: 6px 0 #FF2E7E, -8px 0 #2EF2E6; }
  96% { transform: none; }
}
@media (prefers-reduced-motion: reduce) { .kb-title { animation: none; } }
@media (max-width: 760px) {
  .st-key-karen-hero { padding: 2.2rem 1.2rem 1.6rem !important; }
  .kb-title { font-size: 3.9rem; } .kb-sub { font-size: 1.1rem; }
  .kb-grid { grid-template-columns: 1fr; }
}
</style>
"""


def apply_style():
    st.markdown(STYLE, unsafe_allow_html=True)


def nice_date(iso):
    return datetime.fromisoformat(iso).strftime("%b %-d, %Y")


def nice_time(iso):
    return datetime.fromisoformat(iso).strftime("%b %-d, %Y at %-I:%M %p")


def safe(text):
    """Stop Streamlit from treating $ signs in law text as maths formulas."""
    return text.replace("$", "\\$")


def read_status():
    return json.loads(STATUS_FILE.read_text()) if STATUS_FILE.exists() else {}


def law_dates():
    """When A2AJ collected each law, and when we last checked for updates."""
    status = read_status()
    laws = status.get("laws") or {law["name"]: law["scraped_timestamp"] for law in load_saved_laws()}
    checked = nice_time(status["last_checked"]) if "last_checked" in status else "never"
    return nice_date(max(laws.values())), checked


@st.cache_data(show_spinner=False)
def section_lookup(version):
    """Full saved text and heading of every section, by (law, section number).

    `version` is when chunks.json last changed, so the cache refreshes
    whenever the stored laws change (an update or a fake amendment).
    """
    chunks = json.loads(CHUNKS_FILE.read_text())
    headings = {(c["law"], c["section"]): c["heading"] for c in chunks}
    lookup = {}
    for law in load_saved_laws():
        for number, text in law["sections"].items():
            lookup[(law["name"], number)] = {
                "text": text, "url": law["url"], "heading": headings.get((law["name"], number), ""),
            }
    return lookup


def current_lookup():
    return section_lookup(CHUNKS_FILE.stat().st_mtime)


@st.cache_data(show_spinner=False)
def _section_counts(version):
    chunks = json.loads(CHUNKS_FILE.read_text())
    sections = {(c["law"], c["section"]) for c in chunks}  # repealed/blank sections have no chunks
    counts = {}
    for law, _ in sections:
        counts[law] = counts.get(law, 0) + 1
    return counts


def section_counts():
    """Number of sections with law text in them, per Act (repealed ones excluded)."""
    return _section_counts(CHUNKS_FILE.stat().st_mtime)


def number_word(n):
    """10 -> "ten", for sentences like "the ten Acts"."""
    words = "zero one two three four five six seven eight nine ten eleven twelve".split()
    return words[n] if n < len(words) else str(n)


def grid(items, per_row=3):
    """Lay items out in rows of `per_row` columns; yields (column, item)."""
    items = list(items)
    for start in range(0, len(items), per_row):
        columns = st.columns(per_row, gap="medium")
        for column, item in zip(columns, items[start:start + per_row]):
            yield column, item


def start_chat(text, karen=None):
    """Open the assistant page with this message already sent (and Karen Mode on or off)."""
    st.session_state["pending"] = text
    if karen is not None:
        st.session_state["karen"] = karen
    st.switch_page("views/assistant.py")


def footer(compact=False):
    if compact:  # the chat page: one short line, sources behind a click
        st.markdown(
            """
            <div class="footer compact"><b>Legal information, not legal advice.</b>
              Talk to a lawyer, paralegal or legal clinic about your situation.
              <details><summary>Sources</summary>Provincial law (nine provinces) from the A2AJ Canadian Legal Data project (unofficial
              copy; check <a href="https://www.ontario.ca/laws" target="_blank">ontario.ca/laws</a>), federal rules
              from Justice Laws, and dated copies of company policy pages. Answers are written by Claude, an AI.
              </details></div>
            """,
            unsafe_allow_html=True,
        )
        return
    st.markdown(
        """
        <div class="footer">
          <b>This is legal information, not legal advice.</b> For advice about your situation, talk to a lawyer,
          paralegal or community legal clinic.
          <div class="foot-links">
            <a href="/" target="_self">Home</a><a href="/assistant" target="_self">Assistant</a>
            <a href="/how-it-works" target="_self">How it works</a>
            <a href="/how-it-works#free-legal-help" target="_self">Free legal help</a>
          </div>
          Sources: Provincial law (nine provinces) from the A2AJ Canadian Legal Data project (unofficial copy; check
          <a href="https://www.ontario.ca/laws" target="_blank">ontario.ca/laws</a>), federal rules from Justice Laws,
          and dated copies of company policy pages. Answers are written by Claude, an AI. Photos from
          Wikimedia Commons; credits on the How it works page.
        </div>
        """,
        unsafe_allow_html=True,
    )
