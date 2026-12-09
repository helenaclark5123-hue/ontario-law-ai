"""Shared look and helpers for every page of the website."""

import json
from datetime import datetime

import streamlit as st

from get_laws import load_saved_laws
from make_chunks import chunks_version, load_chunks
from update_laws import STATUS_FILE

# Photos are served from static/ (see .streamlit/config.toml); credits are in
# static/photo_credits.json and shown on the How it works page.
STATIC = "app/static"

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
    "Insurance Act": {
        "topic": "Car accidents and insurance",
        "photo": f"{STATIC}/driving.jpg",
        "about": "Car insurance, accident benefits after a crash, and disputes with your insurer.",
        "examples": [
            "I was hurt in a car accident. What benefits can I get from my insurance?",
            "My insurer denied my accident benefits claim. What can I do?",
        ],
    },
    "Succession Law Reform Act": {
        "topic": "Wills and estates",
        "photo": f"{STATIC}/family.jpg",
        "about": "Making a valid will, what happens with no will, and support for family left out of a will.",
        "examples": [
            "What happens to my parent's property if they died without a will?",
            "Does a handwritten will count?",
        ],
    },
    "Limitations Act, 2002": {
        "topic": "Deadlines to sue",
        "photo": f"{STATIC}/small-claims.jpg",
        "about": "How long you have to start a lawsuit, and when the clock starts.",
        "examples": [
            "How long do I have to sue someone who owes me money?",
            "Is it too late to sue for something that happened three years ago?",
        ],
    },
    "Accessibility for Ontarians with Disabilities Act, 2005": {
        "topic": "Accessibility",
        "photo": f"{STATIC}/disability.jpg",
        "about": "Accessibility standards for businesses and public services, including customer service and websites.",
        "examples": [
            "Does a store have to let my service animal in?",
            "What accessibility rules do businesses in Ontario have to follow?",
        ],
    },    "Substitute Decisions Act, 1992": {
        "topic": "Powers of attorney",
        "photo": f"{STATIC}/consent.jpg",
        "about": "Powers of attorney for property and personal care, guardians, and who decides when someone can't.",
        "examples": [
            "How do I make a power of attorney for my mother?",
            "What can a power of attorney for personal care decide?",
        ],
    },
    "Powers of Attorney Act": {
        "topic": "Powers of attorney",
        "photo": f"{STATIC}/consent.jpg",
        "about": "The older general rules on powers of attorney, used together with the Substitute Decisions Act.",
        "examples": [
            "Does a power of attorney end when the person dies?",
        ],
    },
    "Estates Administration Act": {
        "topic": "Handling an estate",
        "photo": f"{STATIC}/family.jpg",
        "about": "How an estate passes to the estate trustee and heirs, and selling property from an estate.",
        "examples": [
            "My father died. Who handles his estate?",
            "Can the estate trustee sell the house?",
        ],
    },
}

# Topic groups for the tabs on the Home and How it works pages.
GROUPS = {
    "Housing": ["Residential Tenancies Act, 2006", "Condominium Act, 1998", "Trespass to Property Act"],
    "Work": ["Employment Standards Act, 2000", "Occupational Health and Safety Act", "Workplace Safety and Insurance Act, 1997"],
    "Money": ["Consumer Protection Act, 2002", "Payday Loans Act, 2008", "Collection and Debt Settlement Services Act"],
    "Family": ["Family Law Act", "Children's Law Reform Act", "Child, Youth and Family Services Act, 2017",
               "Succession Law Reform Act", "Estates Administration Act", "Substitute Decisions Act, 1992",
               "Powers of Attorney Act"],
    "Health": ["Health Care Consent Act, 1996", "Mental Health Act", "Personal Health Information Protection Act, 2004",
               "Fixing Long-Term Care Act, 2021"],
    "Benefits": ["Ontario Works Act, 1997", "Ontario Disability Support Program Act, 1997"],
    "Rights and school": ["Human Rights Code", "Education Act", "Accessibility for Ontarians with Disabilities Act, 2005"],
    "Driving and court": ["Highway Traffic Act", "Insurance Act", "Provincial Offences Act", "Courts of Justice Act",
                          "Limitations Act, 2002"],
    "Everyday rules": ["Liquor Licence and Control Act, 2019", "Cannabis Control Act, 2017", "Smoke-Free Ontario Act, 2017",
                       "Dog Owners' Liability Act"],
}

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400..600;1,9..144,400..600&family=Inter+Tight:wght@400;500;600;700&display=swap');

:root {
    /* Deep navy with one gold accent. --red is the accent's old name, kept so every rule still uses it. */
    --bg: #0A101F; --navy: #0F1830; --navy-light: #16213F; --panel: #141E39; --panel-2: #0F1830;
    --line: rgba(237,241,250,.12); --line-2: rgba(237,241,250,.22);
    --text: #EDF1FA; --soft: rgba(237,241,250,.82); --muted: rgba(237,241,250,.66); --ink: #EDF1FA;
    --red: #C9A227; --red-soft: #D9B544; --red-dark: #E0C04A; --gold: #C9A227; --on-gold: #1A1404;
    --shadow: none; --shadow-lg: 0 20px 40px rgba(0,0,0,.35);  /* shadows only on hover */
    --display: 'Fraunces', Georgia, serif; --sans: 'Inter Tight', -apple-system, BlinkMacSystemFont, sans-serif;
    --r-s: 8px; --r-m: 12px; --r-l: 14px;  /* one radius family, 8-14px */
}
html, body, [class*="css"], .stMarkdown, .stTextInput input, button, textarea {
    font-family: var(--sans);
}
h1, h2, .serif { font-family: var(--display) !important; font-weight: 500 !important; letter-spacing: -0.02em; color: var(--ink); }
h3, h4 { font-family: var(--sans) !important; font-weight: 600 !important; letter-spacing: -0.01em; color: var(--ink); }
h3 { font-size: 1.45rem !important; margin-top: .4rem !important; }
.block-container { padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1040px; }
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], #MainMenu { display: none; }
/* Links: an underline that grows on hover */
a { color: var(--red-soft) !important; text-decoration: none !important; background: linear-gradient(currentColor, currentColor) 0 100% / 0 1px no-repeat;
    transition: background-size .2s ease-out; }
a:hover { background-size: 100% 1px; }
/* One visible focus ring everywhere, never animated */
:focus-visible { outline: 2px solid var(--red) !important; outline-offset: 2px; }
p, li { color: var(--soft); }
button p { color: inherit !important; }  /* button words take the button's colour */
b, strong { color: var(--ink); font-weight: 600; }

/* Page background: paper */
[data-testid="stApp"] { background: var(--bg) !important; }
/* Full-width bands never cause sideways scrolling */
[data-testid="stAppViewContainer"], [data-testid="stMain"] { overflow-x: hidden; }

/* Top bar: sticky and see-through */
header[data-testid="stHeader"] { background: rgba(10,16,31,.78); backdrop-filter: saturate(1.4) blur(10px);
    -webkit-backdrop-filter: saturate(1.4) blur(10px); border-bottom: 1px solid var(--line); }
[data-testid="stLogo"] { height: 2.1rem; }
/* Page links in the top bar: underline grows on hover, burgundy when active */
header a[data-testid="stTopNavLink"], header [data-testid="stTopNavLink"] { background: linear-gradient(var(--red), var(--red)) 50% 100% / 0 2px no-repeat !important;
    border-radius: 0 !important; transition: background-size .2s ease-out; }
header [data-testid="stTopNavLink"]:hover { background-size: calc(100% - 1rem) 2px !important; }
header [data-testid="stTopNavLink"] span { color: var(--soft); }
header [data-testid="stTopNavLink"][aria-current="page"] span, header [data-testid="stTopNavLink"]:hover span { color: var(--red); }
/* The "Ask a question" button pinned to the right of the top bar */
.nav-cta { position: fixed; top: .85rem; right: 1.4rem; z-index: 1000000; display: inline-flex; align-items: center;
    height: 2.5rem; padding: 0 1.1rem; border-radius: var(--r-s); background: var(--red) !important; color: var(--on-gold) !important;
    font-weight: 600; font-size: .92rem; transition: background-color .15s, transform .15s ease-out !important; }
.nav-cta:hover { background: var(--red-dark) !important; transform: translateY(-1px); }

/* Buttons: colour shift and a small lift on hover, press in on click */
.stButton button, .stDownloadButton button, .stFormSubmitButton button, .stLinkButton a {
    border-radius: var(--r-s); font-weight: 600; min-height: 44px;
    transition: border-color .15s, background-color .15s, color .15s, transform .15s ease-out;
}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover { transform: translateY(-1px); }
.stButton button:active, .stDownloadButton button:active, .stFormSubmitButton button:active { transform: translateY(0) scale(.98); }
.stButton button[kind="secondary"], .stFormSubmitButton button[kind="secondary"] {
    background: var(--panel); border: 1px solid var(--line-2);
}
.stButton button[kind="secondary"]:hover { border-color: var(--red); color: var(--red); background: rgba(201,162,39,.08); }

.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background: var(--red) !important; border-color: var(--red) !important; color: var(--on-gold) !important; }
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primary"]:hover,
.stDownloadButton button[kind="primary"]:hover { background: var(--red-dark) !important; border-color: var(--red-dark) !important; }

/* Labels and headings */
.eyebrow { font-size: .78rem; font-weight: 600; text-transform: uppercase; letter-spacing: .08em; color: var(--red-soft); margin-bottom: .55rem; }
.section-title { font-size: 2rem !important; margin: 0 0 .4rem; padding: 0; }
.section-lead { color: var(--muted); font-size: 1.02rem; max-width: 640px; margin: 0 0 1.6rem; line-height: 1.6; }
.center { text-align: center; }
.center .section-lead { margin-left: auto; margin-right: auto; }
.muted { color: var(--muted); }

/* Suggestion pills */
[class*="st-key-pills"] .stButton button { border-radius: var(--r-s); font-size: .86rem; padding: .3rem .9rem;
    min-height: 36px; background: transparent; border: 1px solid var(--line-2); color: var(--soft); }
[class*="st-key-pills"] .stButton button:hover { border-color: var(--red); color: var(--red); background: rgba(201,162,39,.08); }

/* Page header (How it works) */
.page-hero { padding: 2.6rem 0 1.6rem; margin-bottom: 1.4rem; }
.page-hero h1 { font-size: 2.7rem !important; margin: 0 0 .7rem; padding: 0; max-width: 760px; line-height: 1.1; }
.page-hero p { color: var(--soft); font-size: 1.08rem; max-width: 660px; margin: 0; line-height: 1.6; }

/* Cards (bordered containers named "card-...") */
[class*="st-key-card-"] { background: var(--panel); border-color: var(--line) !important;
                          border-radius: var(--r-m) !important; padding: 1.1rem 1.2rem .9rem !important; }
[class*="st-key-card-"] { transition: transform .2s ease-out, box-shadow .2s ease-out; }
[class*="st-key-card-"]:hover { border-color: var(--line-2) !important; transform: translateY(-2px); box-shadow: var(--shadow-lg); }
.card-title { font-family: var(--display); font-weight: 500; font-size: 1.3rem; color: var(--ink); }
.card-law { font-size: .76rem; color: var(--muted); font-weight: 500; margin: .15rem 0 .55rem; }
.card-text { font-size: .9rem; color: var(--soft); line-height: 1.55; }
/* Example questions inside cards look like links */
[class*="st-key-card-"] [data-testid="stBaseButton-tertiary"] {
    justify-content: flex-start; text-align: left; color: var(--red-soft); padding: .15rem 0; min-height: 0;
}
[class*="st-key-card-"] [data-testid="stBaseButton-tertiary"] p { text-align: left; font-size: .87rem; color: inherit; }
[class*="st-key-card-"] [data-testid="stBaseButton-tertiary"]:hover { color: var(--ink); }

/* Tabs */
[data-baseweb="tab-list"] { gap: .2rem; border-bottom: 1px solid var(--line); }
[data-baseweb="tab"] p { font-size: .9rem; }

/* Chat: like Claude, the assistant writes on the page itself, your messages
   sit in a rounded bubble on the right, and there are no avatars. */
[data-testid="stChatMessage"] { background: transparent; border: 0; padding: .4rem 0; gap: 0; }
[data-testid^="stChatMessageAvatar"] { display: none; }
[data-testid="stChatMessage"]:has(.user-msg) {
    background: var(--panel-2); border: 1px solid var(--line); border-radius: var(--r-m) var(--r-m) 4px var(--r-m);
    padding: .65rem 1.05rem; width: fit-content; max-width: 80%; margin: 1.4rem 0 .6rem auto;
}
[data-testid="stChatMessage"]:has(.user-msg) p { margin: 0; color: var(--ink); }
[data-testid="stChatMessageContent"] { line-height: 1.72; }
[data-testid="stChatMessageContent"] p, [data-testid="stChatMessageContent"] li { color: var(--text); }
[data-testid="stChatInput"] { border-radius: var(--r-m); }
[data-testid="stExpander"] details { border-color: var(--line) !important; border-radius: var(--r-m) !important;
                                      background: var(--panel); }
[data-testid="stExpander"] summary p { font-size: .9rem; color: var(--soft); }
.file-chips { display: flex; flex-wrap: wrap; gap: .4rem; margin-top: .5rem; justify-content: flex-end; }
.file-chip { background: var(--panel); border: 1px solid var(--line-2); border-radius: var(--r-s);
             padding: .25rem .65rem; font-size: .8rem; color: var(--soft); border-left: 3px solid var(--red); }
/* While it works: a card with three bouncing dots, the current step with a moving
   shine, and a thin bar sweeping underneath, so the page never looks frozen. */
.thinking { position: relative; overflow: hidden; display: inline-flex; align-items: center; gap: .75rem;
            color: var(--soft); font-size: .92rem; padding: .7rem 1rem; margin: .2rem 0 .6rem;
            background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-m);
            animation: rise .35s ease-out; }
.thinking::after { content: ""; position: absolute; left: -40%; bottom: 0; height: 2px; width: 40%;
                   background: linear-gradient(90deg, transparent, var(--red), transparent);
                   animation: sweep 1.6s ease-in-out infinite; }
.thinking .dots { display: inline-flex; gap: .28rem; }
.thinking .dot { width: .45rem; height: .45rem; border-radius: 50%; background: var(--red);
                 animation: hop 1.1s ease-in-out infinite; }
.thinking .dot:nth-child(2) { animation-delay: .15s; }
.thinking .dot:nth-child(3) { animation-delay: .3s; }
.thinking .step { background: linear-gradient(90deg, var(--muted) 0%, var(--text) 50%, var(--muted) 100%);
                  background-size: 200% 100%; -webkit-background-clip: text; background-clip: text;
                  color: transparent; animation: shine 2s linear infinite; }
.save-row { font-size: .85rem; color: var(--muted); margin: -.2rem 0 .4rem; }
.save-row a, .kept-files a { color: var(--red); }
.kept-files { font-size: .8rem; color: var(--muted); text-align: right; margin-top: .3rem; }
.st-key-save-row [data-testid="stCaptionContainer"] a { color: var(--red); }
.privacy-note { text-align: center; font-size: .82rem; color: var(--muted); margin-top: .6rem; }
.privacy-note a { color: var(--red); }
.thinking.small { font-size: .82rem; padding: .35rem .7rem; margin: 0; }
.thinking.small .dot { width: .35rem; height: .35rem; }
@keyframes hop { 0%, 60%, 100% { transform: translateY(0); opacity: .45; }
                 30% { transform: translateY(-5px); opacity: 1; } }
@keyframes shine { from { background-position: 100% 0; } to { background-position: -100% 0; } }
@keyframes sweep { from { left: -40%; } to { left: 100%; } }
@keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes fade { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }
@media (prefers-reduced-motion: reduce) {
    .thinking, .thinking::after, .thinking .dot, .thinking .step { animation: none; }
    .thinking .step { color: var(--soft); background: none; } }
/* The options and help box under each full answer */
[class*="st-key-help-"] { border-left: 3px solid var(--red) !important; background: var(--panel) !important; }
[class*="st-key-help-"] li { margin-bottom: .25rem; }
.help-head { font-family: var(--display); font-size: 1.15rem; font-weight: 600; color: var(--text); margin-bottom: .2rem; }
/* Don't grey out the page while an answer is being written */
[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
.mode-tag { display: inline-block; font-size: .8rem; font-weight: 500;
            color: var(--red-soft); border: 1px solid var(--line-2); border-radius: var(--r-s); padding: .12rem .6rem;
            margin-bottom: .5rem; }
.st-key-karen-box { background: var(--panel-2);
                   border: 1px solid var(--line); border-radius: var(--r-m); padding: 1.8rem 1.9rem; }
.st-key-karen-row { margin: -.2rem 0 1rem; }
.searched { color: var(--muted); font-size: .8rem; font-style: italic; margin: 0 0 .5rem; }
.law-title { font-weight: 500; color: var(--ink); margin-top: .6rem; }
.chat-head { text-align: center; padding: 2.2rem 0 .6rem; }
.chat-head h2 { font-size: 2.3rem !important; margin: 0 0 .5rem; padding: 0; }
.chat-head p { color: var(--muted); font-size: .95rem; margin: 0; }

/* Ready-to-copy messages wrap instead of running off the side */
[data-testid="stCode"] pre, [data-testid="stCode"] code { white-space: pre-wrap !important; word-break: break-word; }

/* Footer */
.footer { margin-top: 0; padding: 64px 0 40px; border-top: 1px solid var(--line); color: var(--muted); font-size: .85rem; line-height: 1.65; }
.footer b { color: var(--ink); }
.foot-grid { display: grid; grid-template-columns: 2fr 1fr 1fr; gap: 48px; margin-bottom: 40px; }
.foot-name { display: flex; align-items: center; gap: .6rem; font-family: var(--display); font-weight: 500; font-size: 1.4rem; color: var(--ink); }
.foot-mark { width: 1.1rem; height: 1.1rem; border-radius: 4px; background: var(--red); display: inline-block; }
.foot-brand p { max-width: 380px; margin: .7rem 0 0; color: var(--soft); font-size: .92rem; }
.foot-col { display: flex; flex-direction: column; gap: .5rem; }
.foot-col b { font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); font-weight: 600; margin-bottom: .2rem; }
.foot-col a { color: var(--soft) !important; width: fit-content; font-size: .92rem; }
.foot-col a:hover { color: var(--red) !important; }
.foot-small { padding-top: 24px; border-top: 1px solid var(--line); font-size: .8rem; }
[data-testid="stElementContainer"]:has(.nav-cta) { position: absolute; }

/* Captions use the brighter grey (Streamlit's default is too faint on navy) */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted) !important; }

/* Material icons inside our own HTML */
.mi { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; line-height: 1;
      letter-spacing: normal; text-transform: none; white-space: nowrap; direction: ltr;
      -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga'; -webkit-font-smoothing: antialiased; }
.icon-chip { width: 2.4rem; height: 2.4rem; border-radius: var(--r-s); display: inline-flex; align-items: center;
             justify-content: center; background: transparent; border: 1px solid var(--line-2); color: var(--ink); font-size: 1.3rem; }

/* Sections: short headline + one line, lots of space between */
.sec { text-align: left; margin: 6rem 0 1.8rem; }
.sec h2 { font-size: 2.6rem !important; line-height: 1.1; margin: 0 0 .5rem; padding: 0; }
.sec p { color: var(--muted); margin: 0; max-width: 560px; font-size: 1.05rem; }

/* Three steps with icons */
.flow { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.flow > div { background: var(--panel-2); border: 1px solid var(--line); border-radius: var(--r-m); padding: 1.4rem;
              display: flex; flex-direction: column; gap: .8rem; }
.flow b { color: var(--ink); font-size: 1.15rem; font-family: var(--display); font-weight: 500; font-size: 1.4rem; }
.flow span { color: var(--muted); font-size: .92rem; line-height: 1.5; }

/* Chat page banner photo */
.chat-banner { background-color: #2A3140; background-blend-mode: luminosity; height: 150px; border-radius: var(--r-m); background-size: cover; background-position: center 40%;
               margin: .4rem 0 .2rem; }

/* Trust tiles */
.trust-tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
.trust-tiles > div { background: var(--panel-2); border: 1px solid var(--line); border-radius: var(--r-m); padding: 1.3rem; }
.trust-tiles b { display: block; font-family: var(--display); font-weight: 500; font-size: 1.7rem; color: var(--ink); }
.trust-tiles span { color: var(--muted); font-size: .88rem; }
.trust-tiles b.mi { font-family: 'Material Symbols Rounded' !important; font-size: 1.9rem; margin-bottom: .2rem; }
.trust-tiles a { font-size: .88rem; }

/* Small buttons under each answer, in one row */
[class*="st-key-actions-"] .stButton button, [class*="st-key-actions-"] [data-testid="stPopover"] button {
    min-height: 32px; padding: .28rem .75rem; font-size: .82rem; border-radius: var(--r-s); background: transparent;
    border: 1px solid var(--line-2); color: var(--soft); }
[class*="st-key-actions-"] .stButton button:hover, [class*="st-key-actions-"] [data-testid="stPopover"] button:hover {
    border-color: var(--red); color: var(--red); }
[class*="st-key-actions-"] p { font-size: .82rem; }
.st-key-lawyer-box { background: var(--panel-2); border-color: var(--line) !important; border-radius: var(--r-m) !important; }
.footer.compact { margin-top: 2rem; padding: 0; border-top: 0; font-size: .78rem; }
.footer details { margin-top: .3rem; } .footer summary { cursor: pointer; color: var(--soft); }

/* Free legal help: an even grid of cards */
.help-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.help-grid > div { background: var(--panel-2); border: 1px solid var(--line); border-radius: var(--r-m); padding: 1.1rem 1.2rem;
                   display: flex; flex-direction: column; gap: .4rem; }
.help-grid b { color: var(--red-soft); } .help-grid span { color: var(--soft); font-size: .9rem; line-height: 1.5; }
.help-grid .phone { color: var(--ink); font-weight: 500; margin-top: auto; }


/* Phones */
@media (max-width: 640px) {
    .page-hero h1 { font-size: 2rem !important; }
    .flow, .trust-tiles, .help-grid { grid-template-columns: 1fr !important; }
    .foot-grid { grid-template-columns: 1fr 1fr; gap: 28px; } .foot-brand { grid-column: 1 / -1; }
    .nav-cta { display: none; }  /* the page menu needs the room; the hero has the same button */
    .sec { margin-top: 3rem; }
    .sec h2 { font-size: 1.6rem !important; }
    .stButton button, .stFormSubmitButton button { width: 100%; }
    .section-title { font-size: 1.6rem !important; }
    .block-container { padding-top: 2.4rem; }
}
@media (min-width: 641px) and (max-width: 960px) {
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



# The Consumer Resolution Bot (once called Karen Mode; the code still says "karen"):
# while it's on, the chat page inverts the site's colours: a gold page with navy
# text and navy accents. Navy #0F1830 on light gold #E8CF7A is about 11:1 contrast.
KAREN_STYLE = """
<style>
:root { --k-bg: #E8CF7A; --k-card: #F3E4B0; --k-line: rgba(15,24,48,.28); --k-navy: #0F1830;
        --k-text: #0F1830; --k-muted: #2B3658; --k-gold-text: #F2D675; }
[data-testid="stApp"] { background: var(--k-bg) !important; }
header[data-testid="stHeader"] { background: var(--k-navy) !important; border-bottom: 0 !important; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }
p, li, [data-testid="stChatMessageContent"] p, [data-testid="stChatMessageContent"] li { color: var(--k-text) !important; }
[data-testid="stMainBlockContainer"] h1, [data-testid="stMainBlockContainer"] h2, [data-testid="stMainBlockContainer"] h3, [data-testid="stMainBlockContainer"] h4,
[data-testid="stMainBlockContainer"] b, [data-testid="stMainBlockContainer"] strong, [data-testid="stMainBlockContainer"] label,
[data-testid="stWidgetLabel"] p { color: var(--k-navy) !important; }
[data-testid="stMainBlockContainer"] a { color: var(--k-navy) !important; text-decoration: underline !important; font-weight: 600; }
:focus-visible { outline-color: var(--k-navy) !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .footer, .footer p, .searched { color: var(--k-muted) !important; }
.footer b { color: var(--k-navy) !important; }
[data-testid="stCaptionContainer"] { opacity: 1 !important; }  /* Streamlit fades captions; too faint on gold */
/* The top bar stays navy, so its links keep light text (the gold one is the page you're on) */
header[data-testid="stHeader"] p, header[data-testid="stHeader"] span { color: rgba(237, 241, 250, .82) !important; }
header[data-testid="stHeader"] [aria-current="page"] p, header[data-testid="stHeader"] [aria-current="page"] span { color: var(--k-gold-text) !important; }
/* The switch: a navy track with a gold knob when on */
[data-testid="stCheckbox"] label > div:not([data-testid]) { background: rgba(15, 24, 48, .35) !important; }
[data-testid="stCheckbox"][data-selected="true"] label > div:not([data-testid]) { background: var(--k-navy) !important; }
[data-testid="stCheckbox"] label > div:not([data-testid]) > div { background: var(--k-gold-text) !important; }
/* Buttons: navy with gold text */
.stButton button, .stFormSubmitButton button, [data-testid="stPopover"] button, .stDownloadButton button {
    background: var(--k-card) !important; color: var(--k-navy) !important; border: 1px solid var(--k-line) !important; }
.stButton button p, [data-testid="stPopover"] button p { color: var(--k-navy) !important; }
.stButton button:hover, [data-testid="stPopover"] button:hover { border-color: var(--k-navy) !important; }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background: var(--k-navy) !important; color: var(--k-gold-text) !important; border: 0 !important; }
.stButton button[kind="primary"] p, .stDownloadButton button[kind="primary"] p { color: var(--k-gold-text) !important; }
[class*="st-key-pills"] .stButton button { background: var(--k-navy) !important; border: 0 !important; }
[class*="st-key-pills"] .stButton button p { color: var(--k-gold-text) !important; }
[class*="st-key-pills"] .stButton button:hover { background: #1B2A52 !important; }
/* Chat */
[data-testid="stChatMessage"] { background: var(--k-card) !important; border: 1px solid var(--k-line) !important; }
[data-testid="stChatMessage"]:has(.user-msg) { background: var(--k-navy) !important; border: 0 !important; }
[data-testid="stChatMessage"]:has(.user-msg) p { color: #FFFFFF !important; }
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] { background: var(--k-navy) !important; color: var(--k-gold-text) !important; }
[data-testid="stChatInput"], [data-testid="stChatInput"] > div { background: #FFFFFF !important; border: 2px solid var(--k-navy) !important; }
[data-testid="stChatInput"] textarea { color: var(--k-navy) !important; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--k-muted) !important; }
[data-testid="stExpander"] details { background: var(--k-card) !important; border-color: var(--k-line) !important; }
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span { color: var(--k-navy) !important; }
[data-testid="stCode"] pre, pre { background: var(--k-navy) !important; border: 0 !important; border-radius: var(--r-m) !important; }
[data-testid="stCode"] code, pre code { color: #FFFFFF !important; }
[class*="st-key-pro-"], [class*="st-key-danger-"], [class*="st-key-help-"], .st-key-lawyer-box, [data-testid="stPopoverBody"] {
    background: var(--k-card) !important; border-color: var(--k-line) !important; }
[class*="st-key-help-"] { border-left: 3px solid var(--k-navy) !important; }
.mode-tag { background: var(--k-navy) !important; color: var(--k-gold-text) !important; border: 0 !important; }
.file-chip { background: var(--k-card) !important; color: var(--k-navy) !important; border-left-color: var(--k-navy) !important; }
.thinking .dot { background: var(--k-navy) !important; }
.thinking, .thinking .step { color: var(--k-navy) !important; background: var(--k-card) !important; border-color: var(--k-line) !important; }
.thinking::after { background: linear-gradient(90deg, transparent, var(--k-navy), transparent) !important; }
.privacy-note, .privacy-note a { color: var(--k-muted) !important; }
/* The big title */
.k-head { text-align: center; padding: 2.4rem 0 .4rem; }
.k-kicker { font-size: .8rem; letter-spacing: .14em; text-transform: uppercase; font-weight: 600; color: var(--k-muted); margin-bottom: .8rem; }
.k-title { font-family: var(--display); font-weight: 600; color: var(--k-navy); font-size: 4.6rem; line-height: .95;
    letter-spacing: -0.02em; }
.k-title span { font-style: italic; }
.k-sub { color: var(--k-navy); font-size: 1.2rem; font-weight: 500; margin: 1.1rem 0 1.2rem; }
.k-stickers { display: flex; justify-content: center; flex-wrap: wrap; gap: .5rem; margin-bottom: 1.2rem; }
.k-sticker { font-weight: 600; font-size: .86rem; color: var(--k-gold-text); padding: .4rem .9rem; border-radius: 999px;
    background: var(--k-navy); }
@media (max-width: 640px) { .k-title { font-size: 2.9rem; } }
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

    `version` changes whenever the chunk files in data/chunks/ change, so the cache refreshes
    whenever the stored laws change (an update or a fake amendment).
    """
    chunks = load_chunks()
    headings = {(c["law"], c["section"]): c["heading"] for c in chunks}
    lookup = {}
    for law in load_saved_laws():
        for number, text in law["sections"].items():
            lookup[(law["name"], number)] = {
                "text": text, "url": law["url"], "heading": headings.get((law["name"], number), ""),
            }
    return lookup


def current_lookup():
    return section_lookup(chunks_version())


@st.cache_data(show_spinner=False)
def _section_counts(version):
    chunks = load_chunks()
    sections = {(c["law"], c["section"]) for c in chunks}  # repealed/blank sections have no chunks
    counts = {}
    for law, _ in sections:
        counts[law] = counts.get(law, 0) + 1
    return counts


def section_counts():
    """Number of sections with law text in them, per Act (repealed ones excluded)."""
    return _section_counts(chunks_version())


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
    """Open the assistant page with this message already sent (and the Consumer Resolution Bot on or off)."""
    st.session_state["pending"] = text
    if karen is not None:
        st.session_state["karen"] = karen
    st.switch_page("views/assistant.py")


def footer(compact=False):
    if compact:  # the chat page: one short line, sources behind a click
        from accounts import available
        saved = "Saved only if you sign in" if available() else "Your files are read, not stored"
        st.markdown(
            f"""
            <div class="footer compact"><b>Legal information, not legal advice.</b>
              Talk to a lawyer, paralegal or legal clinic about your situation.
              {saved} (<a href="how-it-works#privacy" target="_self">privacy</a>).
              <details><summary>Sources</summary>Provincial and territorial law from the A2AJ Canadian Legal Data project (unofficial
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
          <div class="foot-grid">
            <div class="foot-brand">
              <div class="foot-name"><span class="foot-mark"></span>The Bridge</div>
              <p>A consumer resolution platform helping people across Canada understand the law that applies to them.</p>
            </div>
            <div class="foot-col"><b>Product</b>
              <a href="assistant" target="_self">Open the assistant</a>
              <a href="how-it-works" target="_self">How it works</a>
              <a href="how-it-works#free-legal-help" target="_self">Free legal help</a></div>
            <div class="foot-col"><b>Legal</b>
              <a href="how-it-works#information-not-advice" target="_self">Not legal advice</a>
              <a href="how-it-works#privacy" target="_self">Privacy</a>
              <a href="how-it-works" target="_self">Sources and photo credits</a></div>
          </div>
          <div class="foot-small">
            <b>This is legal information, not legal advice.</b> For advice about your situation, talk to a lawyer,
            paralegal or community legal clinic.<br>
            Sources: Provincial and territorial law from the A2AJ Canadian Legal Data project (unofficial copy; check
            <a href="https://www.ontario.ca/laws" target="_blank">ontario.ca/laws</a>), federal rules from Justice Laws,
            and dated copies of company policy pages. Answers are written by Claude, an AI.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
