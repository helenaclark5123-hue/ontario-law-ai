"""The chat assistant: people describe their situation and get cited answers."""

import html
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import anthropic
import requests
import streamlit as st

import accounts

from answer import NOT_FOUND, MissingKeyError
from chat import prepare_turn, stream_reply
from citations import check_citations, extract_citations
from entropy import quick_confidence
from flags import form_url, send_to_form
from evidence import (FILE_TYPES, MAX_FILE_MB, MAX_FILES_PER_MESSAGE, MAX_FILES_TOTAL,
                      FileProblem, to_block)
from get_laws import PROVINCE_REGULATIONS, PROVINCES, REGULATIONS, cite
from help import (ESCALATION_BY_PROVINCE, FAMILY_ACTS, FREE_HELP_BY_PROVINCE, NEXT_STEPS,
                  POLICY_NEXT_STEPS_BY_PROVINCE)
from search import retrieve
from summary import build_summary, make_pdf
from ui import CHAT_PHOTO, KAREN_STYLE, STATIC, TROUBLE, log_error, GROUPS, LAWS, current_lookup, footer, law_dates, safe

# A narrower column reads better for a conversation.
st.markdown(
    "<style>.block-container, [data-testid='stBottomBlockContainer'] { max-width: 840px; }</style>",
    unsafe_allow_html=True,
)

st.markdown(
    """<style>
    .st-key-pro-box, [class*="st-key-pro-"] { border-color: var(--red) !important; background: rgba(213,43,30,.07); }
    [class*="st-key-danger-"] { border: 2px solid var(--red) !important; background: rgba(213,43,30,.16); }
    </style>""",
    unsafe_allow_html=True,
)

PARENT = {r["name"]: r["parent"] for r in REGULATIONS + PROVINCE_REGULATIONS}  # regulation -> its Act
# Where people can say they live. "OTHER" means Nunavut or outside Canada: The Bridge has no
# provincial or territorial law there yet, so only federal laws are searched.
PROVINCE_CHOICES = [*PROVINCES.items(), ("OTHER", "Somewhere else")]

# Topic groups for the welcome message, e.g. "housing", "work", "money".
TOPICS = [group.lower() for group in GROUPS]

SUGGESTIONS = [
    "My landlord is trying to kick me out",
    "Can my boss make me work 13 hours?",
    "Air Canada lost my bag. What can I get?",
    "Can I cancel my cell phone contract early?",
]


# Karen Mode: small, everyday disputes with a business.
KAREN_SUGGESTIONS = [
    "The restaurant got my order wrong",
    "My delivery order arrived missing items",
    "I was charged twice for the same purchase",
    "The store won't take back a broken item",
]
KAREN_HELP = ("For small disputes with a business, like a wrong order, a double charge or a refused return. "
              "You get what the business's policy and the law say, what to ask for, and polite, firm scripts "
              "for what to say and write.")


def karen_toggle():
    st.toggle("Consumer Resolution Bot", key="karen", help=KAREN_HELP)


def section_title(law, number, info):
    return cite(law, number) + (f" — {info['heading']}" if info["heading"] else "")


def show_laws(message, lookup):
    """A "Laws used" drop-down under a reply: the full text of every section
    the reply cites, then the other sections that were searched."""
    cited = [
        (c["law"], c["section"]) for c in extract_citations(message["content"], None)
        if (c["law"], c["section"]) in lookup
    ]
    searched = [(s["law"], s["section"]) for s in message["sections"]]
    others = [s for s in dict.fromkeys(searched) if s not in cited]
    label = f"Laws used ({len(cited)})" if cited else f"Law sections found ({len(others)})"
    with st.expander(label, icon=":material/gavel:"):
        for law, number in cited:
            info = lookup[(law, number)]
            st.markdown(f'<div class="law-title">{html.escape(section_title(law, number, info))}</div>',
                        unsafe_allow_html=True)
            st.markdown(safe(info["text"]).replace("\n", "  \n"))
            st.caption(f"Official version: [{info['url']}]({info['url']}) (find section {number})")
        if others:
            st.caption("Also searched: " + "; ".join(
                f"{law.split(',')[0]} s. {n}" for law, n in others
            ))


def cited_policies(message):
    """Policy passages from the policy library that the reply actually mentions, by source."""
    by_source = {}
    for p in message.get("policies", []):
        if p["name"] in message["content"] or p["name"].split(":")[0] + ":" in message["content"]:
            by_source.setdefault(p["name"], []).append(p)
    return by_source


def show_policies(message):
    """A drop-down with the exact policy text the reply used, with its official page and date."""
    used = cited_policies(message)
    if not used:
        return
    with st.expander(f"Policies and rules used ({len(used)})", icon=":material/policy:"):
        for name, passages in used.items():
            first = passages[0]
            st.markdown(f'<div class="law-title">{html.escape(name)}</div>', unsafe_allow_html=True)
            st.caption(f"{first['kind']}. Checked on {first['checked']}. Official page: [{first['url']}]({first['url']})")
            for p in passages:
                st.markdown(f"**{html.escape(p['heading'])}**")
                st.markdown(safe(p["text"]).replace("\n", "  \n"))


def cited_acts(message):
    """The Acts an answer cites (a regulation counts as its parent Act)."""
    laws = [c["law"] for c in extract_citations(message["content"], None)]
    return list(dict.fromkeys(PARENT.get(law, law) for law in laws))


def links(items):
    return " · ".join(f"[{name}]({url})" for name, url in items)


def danger_box(i):
    with st.container(border=True, key=f"danger-{i}"):
        st.markdown("**If you or someone else is in immediate danger, call 911.** "
                    "Your safety comes first. The legal information below can wait.")


def next_steps(i, message):
    """The pro box (when needed), then options people typically have."""
    acts = cited_acts(message)
    flags = message.get("flags", {})
    province = message.get("province", "ON")
    escalation = ESCALATION_BY_PROVINCE.get(province, ESCALATION_BY_PROVINCE["ON"])
    reasons = [key for key in ("criminal", "court_date", "immigration") if flags.get(key)]
    if FAMILY_ACTS & set(acts):
        reasons.append("family")
    if message.get("confidence", (None,))[0] == "low":
        reasons.append("uncertain")
    if reasons:
        with st.container(border=True, key=f"pro-{i}"):
            st.markdown("**This one is worth talking to a professional about.** " +
                        " ".join(escalation[r][0] for r in reasons) +
                        " A lawyer or legal clinic can look at your exact situation, and there is free help:")
            if province == "OTHER":
                st.markdown("Look up legal aid and community legal clinics in your province or territory.")
            else:
                items = list(dict.fromkeys(item for r in reasons for item in escalation[r][1]))
                st.markdown(links(items))
    groups = [ps[0]["group"] for ps in cited_policies(message).values()]
    policy_steps = POLICY_NEXT_STEPS_BY_PROVINCE.get(province, POLICY_NEXT_STEPS_BY_PROVINCE["ON"])
    bodies = list(dict.fromkeys([b for g in groups for b in policy_steps.get(g, [])]
                                + [b for act in acts for b in NEXT_STEPS.get(act, [])]))[:4]
    free = FREE_HELP_BY_PROVINCE.get(province, [])
    if not bodies and not free:
        return
    with st.container(border=True, key=f"help-{i}"):
        st.markdown('<div class="help-head">Your options and where to get help</div>', unsafe_allow_html=True)
        if bodies:
            st.markdown("**Where people in this situation can go**")
            for name, what, url in bodies:
                st.markdown(f"- **[{name}]({url})**: {what}")
        if free:
            st.markdown("**Free and low-cost legal help, and finding a lawyer**")
            for name, what, url, phone in free[:6]:
                st.markdown(f"- **[{name}]({url})**: {what}" + (f" Phone: {phone}." if phone else ""))
        if acts:
            st.markdown("**Sources**: " + "; ".join(acts) + ". The exact sections, with links to the official "
                        "versions, are under *Laws used* above.")
        st.caption("This is general information about where people go, not advice about your case. "
                   "More help is listed on the How it works page.")


def asks_first(message):
    """True when the reply only asks follow-up questions (no law cited yet)."""
    content = message["content"]
    return not extract_citations(content, None) and NOT_FOUND not in content and "?" in content


@st.cache_resource
def check_pool():
    """Background workers for the "How sure is this?" check, shared by everyone."""
    return ThreadPoolExecutor(max_workers=6)


def start_check(index, message):
    """Start the "How sure is this?" check in the background as soon as an
    answer is written, so the result is usually ready before anyone asks."""
    if message.get("error") or asks_first(message) or not message.get("sections"):
        return
    question = message.get("searched") or message.get("question", "")
    st.session_state.setdefault("checks", {})[index] = check_pool().submit(
        quick_confidence, anthropic.Anthropic(), question, message["sections"])
    st.session_state.setdefault("cite_checks", {})[index] = check_pool().submit(
        citation_check, anthropic.Anthropic(), message["content"], message["sections"])


def citation_check(client, answer_text, sections):
    """Read every law section the answer cites and check it says what the answer
    claims (three AI judges vote, as in the tests). Returns a short list."""
    found, _ = check_citations(client, answer_text, sections)
    return [{"ref": cite(c["law"], c["section"]), "status": c["status"],
             "reason": c.get("reason", "").split("  [votes:")[0]}
            for c in found if c["law"] != "unknown law"]  # no law named: nothing to check


@st.fragment(run_every=2)
def check_running(job, text="Checking how sure this is"):
    """While a background check runs: a small moving note, refreshed every 2 seconds."""
    if job.done():
        st.rerun()
    st.markdown(SMALL_THINKING.format(text), unsafe_allow_html=True)


def cited_law_check(i, message):
    """The live citation check: does each cited section say what the answer claims?
    Problems are shown plainly; a clean result is one quiet line."""
    job = st.session_state.get("cite_checks", {}).get(i)
    if job is not None and "citation_check" not in message:
        if not job.done():
            check_running(job, "Checking each cited section against the law")
            return
        st.session_state["cite_checks"].pop(i)
        try:
            message["citation_check"] = job.result()
            autosave()
        except (anthropic.AnthropicError, KeyError, ValueError) as e:
            log_error("citation check", e)
            return
    results = message.get("citation_check")
    if not results:
        return
    problems = [c for c in results if c["status"] in ("unsupported", "not_found")]
    if problems:
        items = "\n".join(
            f"- **{c['ref']}**: " + ("this section isn't in The Bridge's copy of the law."
                                     if c["status"] == "not_found" else c["reason"][:400])
            for c in problems)
        st.warning(f"**Check this before relying on it.** The Bridge read the cited law again, and "
                   f"{'this part' if len(problems) == 1 else 'these parts'} of the answer may say more than "
                   f"the law does:\n\n{items}\n\nRead the section yourself, or ask a legal clinic.",
                   icon=":material/report:")
    else:
        checked = sum(c["status"] == "verified" for c in results)
        n = len(results)
        which = "the cited section" if n == 1 else "both cited sections" if n == 2 else f"all {n} cited sections"
        rest = (" and found nothing the law doesn't support." if checked == n else
                "; none were contradicted, though none clearly match the answer either." if checked == 0 else
                f"; {checked} clearly {'matches' if checked == 1 else 'match'} the answer and none were contradicted.")
        st.caption(f"Citations checked: The Bridge re-read {which}{rest}")


def how_sure(i, message, question):
    """The "How sure is this?" check: the semantic entropy confidence score."""
    job = st.session_state.get("checks", {}).get(i)
    if job is not None and "confidence" not in message:
        if not job.done():
            check_running(job)
            return
        st.session_state["checks"].pop(i)
        try:
            message["confidence"] = job.result()
            autosave()
        except anthropic.AnthropicError as e:
            log_error("how sure", e)  # fall back to the button below
    if "confidence" in message:
        label, h, sizes = message["confidence"]
        text = {"high": "All 5 answers agreed, so The Bridge is fairly confident about what these law sections say.",
                "medium": f"Most answers agreed ({sizes} split), but not all. Read the cited sections carefully.",
                "low": f"The answers disagreed ({sizes} split), so The Bridge may be guessing. "
                       "Please check with a professional."}[label]
        st.caption(f"Confidence: **{label}**. {text}")
    elif st.button("How sure is this?", key=f"sure-{i}", icon=":material/fact_check:",
                   help="The Bridge answers the same question 5 more times from the same law sections. "
                        "If the answers disagree, it's probably guessing. Usually takes under 15 seconds."):
        with st.spinner("Asking itself the same question 5 times and comparing the answers..."):
            try:
                message["confidence"] = quick_confidence(anthropic.Anthropic(), message.get("searched") or question,
                                                         message["sections"])
            except anthropic.AnthropicError as e:
                log_error("how sure", e)
                st.error(TROUBLE)
                return
        st.rerun()


def stored_files(files):
    """Links to the original files kept with a saved conversation (links last an hour)."""
    user, links = accounts.current_user()["id"], []
    for f in files:
        try:
            url = accounts.store().file_link(user, f["path"])
        except (requests.RequestException, OSError, ValueError) as e:
            log_error("file link", e)
            url = None
        if url:
            links.append(f'<a href="{html.escape(url)}" target="_blank">{html.escape(f["name"])}</a>')
    if links:
        st.markdown('<div class="kept-files">Your files: ' + " · ".join(links) + "</div>", unsafe_allow_html=True)


def all_documents():
    """Notes on every file shared so far in this conversation."""
    return [d for m in st.session_state["messages"] for d in m.get("files", [])]


def file_chips(files):
    chips = "".join(f'<span class="file-chip">{html.escape(f["name"])}</span>' for f in files)
    st.markdown(f'<div class="file-chips">{chips}</div>', unsafe_allow_html=True)


def show_documents(documents):
    """A drop-down with what The Bridge read in each shared file, so people can check it."""
    with st.expander(f"Read {len(documents)} document{'s' if len(documents) > 1 else ''}",
                     icon=":material/description:"):
        for d in documents:
            st.markdown(f"**{html.escape(d['name'])}**: {html.escape(d['what'])}")
            st.markdown(safe(d["notes"]).replace("\n", "  \n"))
        st.caption("This is what The Bridge took from your files. If something is wrong or missing, "
                   "tell it in the chat.")


def key_check():
    """A safe description of the API key in use, for fixing key problems. It never shows the key:
    the fingerprint is a one-way scramble that only says whether two keys are the same."""
    import hashlib
    import os
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        return "Key check: no key was found."
    starts = "yes" if key.startswith("sk-ant-") else "no"
    odd = "yes" if any(c in key for c in " '\"\u201c\u201d\n\t") else "no"
    fingerprint = hashlib.sha256(key.encode()).hexdigest()[:8]
    return (f"Key check: {len(key)} characters, starts with sk-ant-: {starts}, "
            f"spaces or quotes inside: {odd}, fingerprint {fingerprint}.")


THINKING = ('<div class="thinking"><span class="dots"><span class="dot"></span><span class="dot"></span>'
            '<span class="dot"></span></span><span class="step">{}...</span></div>')


SMALL_THINKING = ('<div class="thinking small"><span class="dots"><span class="dot"></span><span class="dot"></span>'
                  '<span class="dot"></span></span><span class="step">{}...</span></div>')


def reply_to(message, new_files=()):
    """Answer a new message live: show each step while it searches, then type
    the answer out as it's written (like Claude). Returns the stored reply."""
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state["messages"] if not m.get("error")
    ]
    status = st.empty()

    def progress(text):
        status.markdown(THINKING.format(html.escape(text)), unsafe_allow_html=True)

    progress("Reading your message")
    try:
        karen = st.session_state.get("karen", False)
        province = st.session_state.get("province") or "ON"
        turn = prepare_turn(history, message, progress=progress, documents=all_documents(),
                            new_files=new_files, karen=karen, province=province)
        if turn["new_documents"]:
            show_documents(turn["new_documents"])
        if history:
            st.markdown(f'<div class="searched">Searched the laws for: {html.escape(turn["question"])}</div>',
                        unsafe_allow_html=True)
        if turn["flags"].get("danger"):
            danger_box("live")
        # Keep the moving indicator up until the first words arrive, so there's
        # no still gap between searching and writing.
        progress("Writing your answer")
        box, text = st.empty(), ""
        for piece in stream_reply(turn):
            if not text:
                status.empty()
            text += piece
            box.markdown(safe(text) + " ▍")
        status.empty()
        box.markdown(safe(turn["reply"]))
        return {"role": "assistant", "content": turn["reply"], "sections": turn["sections"],
                "searched": turn["question"] if history or new_files else "", "flags": turn["flags"],
                "documents": turn["new_documents"], "policies": turn["policies"], "karen": karen,
                "province": province}
    except MissingKeyError as e:
        log_error("answer", f"{e} No ANTHROPIC_API_KEY in Secrets or .env.")
        error = TROUBLE
    except anthropic.AuthenticationError as e:
        log_error("answer", f"{e} The API key was rejected. {key_check()}")
        error = TROUBLE
    except anthropic.AnthropicError as e:
        log_error("answer", e)
        error = TROUBLE
    status.empty()
    return {"role": "assistant", "content": error, "sections": retrieve([message]), "error": True}


# Flags are kept in two places: logs/flags.jsonl (on my computer; Streamlit Cloud
# wipes it when the app restarts) and, when FLAGS_FORM_URL is set, a Google Form
# whose answers collect in a Google Sheet (permanent). See flags.py.
FLAGS_FILE = Path(__file__).parent.parent / "logs" / "flags.jsonl"


def save_flag(question, message, comment):
    """Save one flagged answer to logs/flags.jsonl and, if set up, the Google Form."""
    FLAGS_FILE.parent.mkdir(exist_ok=True)
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "question": question,
        "searched": message.get("searched", ""),
        "answer": message["content"],
        "sections": [f"{s['law']}, s. {s['section']}" for s in message["sections"]],
        "comment": comment.strip(),
    }
    with FLAGS_FILE.open("a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    if form_url() and not send_to_form(record):
        log_error("flag", "The flag couldn't be sent to the Google Form (it's still in logs/flags.jsonl).")


def flag_button(i, question, message):
    """A small "Flag this answer" pop-up under each reply."""
    flagged = st.session_state.setdefault("flagged", set())
    if i in flagged:
        st.caption("Thanks, this answer was flagged for review.")
        return
    with st.popover("Flag this answer", icon=":material/flag:"):
        st.caption("Think this answer is wrong or unclear? Flag it so it can be checked against the law. "
                   "Your question and this answer are saved for review.")
        with st.form(f"flag-{i}", border=False):
            comment = st.text_area("What looks wrong? (optional)", key=f"flag-comment-{i}")
            if st.form_submit_button("Send flag", type="primary"):
                save_flag(question, message, comment)
                flagged.add(i)
                st.rerun()


def suggest(text):
    st.session_state["pending"] = text


def autosave(files=()):
    """Save the conversation for signed-in people. A failed save never breaks the chat."""
    try:
        if accounts.save_current(files):
            st.session_state["save_failed"] = False
    except (requests.RequestException, OSError, ValueError) as e:
        log_error("save", e)
        st.session_state["save_failed"] = True


def move_to_project():
    choice = st.session_state.get("project-pick")
    st.session_state["project_id"] = None if choice == "none" else choice
    if st.session_state.get("conversation_id"):
        autosave()


def account_row():
    """Under the top row: where this conversation is saved, or an offer to sign in."""
    if not accounts.available():
        return
    if not accounts.can_save():
        st.markdown('<div class="save-row">Want to keep this conversation? '
                    '<a href="account" target="_self">Sign in with Google</a> to save it and group it into projects.'
                    '</div>', unsafe_allow_html=True)
        return
    try:
        projects = accounts.store().projects(accounts.current_user()["id"])
    except (requests.RequestException, OSError, ValueError) as e:
        log_error("projects", e)
        projects = []
    names = {"none": "No project", **{p["id"]: p["name"] for p in projects}}
    current = st.session_state.get("project_id") or "none"
    if current not in names:
        current = "none"
    with st.container(horizontal=True, vertical_alignment="center", key="save-row"):
        if st.session_state.get("save_failed"):
            st.caption(":material/cloud_off: Couldn't save just now. It will try again with your next message.")
        else:
            st.markdown('<div class="save-row">Saved to <a href="account" target="_self">your conversations</a>'
                        '</div>', unsafe_allow_html=True)
        st.selectbox("Project", list(names), index=list(names).index(current), format_func=names.get,
                     key="project-pick", on_change=move_to_project, label_visibility="collapsed", width=220)


def new_conversation():
    st.session_state.pop("conversation_id", None)
    st.session_state["messages"] = []
    st.session_state["province"] = None
    st.session_state.pop("waiting", None)
    st.session_state.pop("checks", None)
    st.session_state.pop("cite_checks", None)


def choose_province(code):
    """Save where the person lives, then answer the message that was waiting."""
    st.session_state["province"] = code
    st.session_state["resume"] = st.session_state.pop("waiting", None)


def change_province():
    st.session_state["province"] = None


messages = st.session_state.setdefault("messages", [])
# Keep the Karen Mode switch's setting when people visit other pages and come back.
st.session_state["karen"] = st.session_state.get("karen", False)
lookup = current_lookup()
collected, _ = law_dates()

# ---- Header -----------------------------------------------------------------
karen_on = st.session_state.get("karen", False)
if karen_on:
    st.markdown(KAREN_STYLE, unsafe_allow_html=True)  # the whole page switches to the dark Karen Mode look
if not messages and karen_on:
    st.markdown(
        '<div class="k-head"><div class="k-kicker">The Bridge</div><div class="k-title">Consumer <span>Resolution</span> Bot</div>'
        '<div class="k-sub">Get your money back. <span>Keep your dignity.</span></div>'
        '<div class="k-stickers"><span class="k-sticker">Where you stand</span>'
        '<span class="k-sticker">What to ask for</span><span class="k-sticker">What to say</span></div></div>',
        unsafe_allow_html=True,
    )
    with st.container(key="karen-row", horizontal=True, horizontal_alignment="center"):
        karen_toggle()
elif not messages:
    head = "<h2>Your question, answered from the law</h2><p>Tell me what happened in your own words. I'll find the law that applies.</p>"
    st.markdown(f'<div class="chat-banner" style="background-image: url(\'{STATIC}/{CHAT_PHOTO}\')"></div>'
                f'<div class="chat-head">{head}</div>', unsafe_allow_html=True)
    with st.container(key="karen-row", horizontal=True, horizontal_alignment="center"):
        karen_toggle()
else:
    mode, where, action = st.columns([2.1, 2.1, 1.3], vertical_alignment="center")
    with mode:
        karen_toggle()
    if st.session_state.get("province"):
        with where, st.container(horizontal=True, vertical_alignment="center", key="province-row"):
            st.caption(f"Answers use: **{dict(PROVINCE_CHOICES)[st.session_state['province']]}**")
            st.button("Change", type="tertiary", on_click=change_province, key="province-change")
    action.button("New conversation", icon=":material/add:", on_click=new_conversation, use_container_width=True)
    account_row()

# ---- Don't jump to the bottom of a long answer --------------------------------
# Streamlit keeps a chat page scrolled to the very bottom while an answer is
# written, so a long answer ends up with its start off the top of the screen.
# This stops that automatic scrolling at the start of the latest question: the
# question stays near the top and the answer flows underneath. The person can
# still scroll down themselves (that never goes through this rule).
SCROLL_HOLD = """<script>
(() => {
  if (window.__bridgeScrollHold) return;
  window.__bridgeScrollHold = true;
  const real = Object.getOwnPropertyDescriptor(Element.prototype, "scrollTop");
  const GAP = 90;  // room for the top bar
  function limitFor(box) {
    const asks = box.querySelectorAll('[data-testid="stChatMessage"]:has(.user-msg)');
    if (!asks.length) return 0;  // nothing asked yet: keep the page at its top
    const last = asks[asks.length - 1];
    const top = last.getBoundingClientRect().top - box.getBoundingClientRect().top + real.get.call(box);
    return Math.max(0, top - GAP);
  }
  function patch() {
    const box = document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
    if (!box || box.__bridgeHeld) return;
    box.__bridgeHeld = true;
    // Streamlit may already have pulled an empty chat to the bottom, hiding its heading.
    if (!box.querySelector('[data-testid="stChatMessage"]')) real.set.call(box, 0);
    Object.defineProperty(box, "scrollTop", {
      configurable: true,
      get() { return real.get.call(this); },
      set(value) {
        const limit = limitFor(this), now = real.get.call(this);
        if (value <= limit || value <= now) { real.set.call(this, value); return; }
        // Going further down than the latest question: stop there, and never pull
        // the reader back up if they've already scrolled past it themselves.
        const target = Math.min(value, Math.max(limit, now));
        if (target !== now) real.set.call(this, target);
      },
    });
  }
  // When a new question is sent, bring it up near the top of the screen as the
  // answer grows underneath, so the answer is read from its start. Stops as soon
  // as the question is there, the person scrolls themselves, or after a minute.
  let lastKey = null, want = 0;
  const stop = () => { want = 0; };
  ["wheel", "touchstart", "keydown", "mousedown"].forEach(e => window.addEventListener(e, stop, {passive: true, capture: true}));
  function bringUp() {
    const box = document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
    if (!box) return;
    const asks = box.querySelectorAll('[data-testid="stChatMessage"]:has(.user-msg)');
    const key = asks.length + ":" + (asks.length ? asks[asks.length - 1].textContent.slice(0, 200) : "");
    if (key !== lastKey) { if (lastKey !== null && asks.length) want = Date.now(); lastKey = key; }
    if (!want || Date.now() - want > 60000) return;
    const limit = limitFor(box), most = box.scrollHeight - box.clientHeight;
    const target = Math.min(limit, most), now = real.get.call(box);
    if (target > now + 2) real.set.call(box, target);
    if (now >= limit - 2) want = 0;
  }
  patch();
  setInterval(patch, 500);
  setInterval(bringUp, 250);
})();
</script>"""
st.html(SCROLL_HOLD, unsafe_allow_javascript=True)

# ---- Conversation -----------------------------------------------------------
# The chat box is always pinned to the bottom, so reading it here changes nothing
# on screen, but lets the welcome disappear the moment a message is sent.
typed = st.chat_input("Describe your situation, or attach a letter, notice or photo...",
                      accept_file="multiple", file_type=FILE_TYPES, max_upload_size=MAX_FILE_MB)
uploads = list(typed.files) if typed else []
new = (typed.text.strip() if typed else "") or st.session_state.pop("pending", None)
if uploads and not new:
    new = "I've attached some documents about my situation. What does the law say?"

# The welcome lives in a placeholder that is always created, so when a message is
# sent it is cleared at once instead of lingering under the new message.
welcome = st.empty()
if not messages and not new and not st.session_state.get("waiting"):
    with welcome.container():
        with st.container(key="pills-chat", horizontal=True, horizontal_alignment="center"):
            for i, text in enumerate(KAREN_SUGGESTIONS if karen_on else SUGGESTIONS):
                st.button(text, key=f"suggest-{i}", on_click=suggest, args=(text,))
        saved = "and saved only if you sign in" if accounts.available() else "not stored"
        st.markdown(f'<div class="privacy-note">Your messages and files are read to answer you, {saved}. '
                    'Cover your SIN and bank numbers before attaching a letter. '
                    '<a href="how-it-works#privacy" target="_self">Your privacy</a></div>', unsafe_allow_html=True)

for i, message in enumerate(messages):
    with st.chat_message(message["role"], avatar=":material/gavel:" if message["role"] == "assistant" else ":material/person:"):
        if message.get("karen"):
            st.markdown('<span class="mode-tag">Consumer Resolution Bot</span>', unsafe_allow_html=True)
        if message.get("searched"):
            st.markdown(f'<div class="searched">Searched the laws for: {html.escape(message["searched"])}</div>',
                        unsafe_allow_html=True)
        for problem in message.get("problems", []):
            st.warning(problem, icon=":material/attach_file:")
        if message.get("documents"):
            show_documents(message["documents"])
        if message.get("flags", {}).get("danger"):
            danger_box(i)
        if message.get("error"):
            st.error(message["content"])
        else:
            st.markdown(safe(message["content"]))
        if message["role"] == "user":
            if message.get("files"):
                file_chips(message["files"])
            if message.get("stored_files") and accounts.can_save():
                stored_files(message["stored_files"])
            st.markdown('<span class="user-msg"></span>', unsafe_allow_html=True)  # tints the bubble
        if message["role"] == "assistant":
            if not message.get("error") and asks_first(message):
                continue  # just follow-up questions: the laws and help come with the full answer
            show_laws(message, lookup)
            show_policies(message)
            if not message.get("error"):
                question = messages[i - 1]["content"] if i else ""
                cited_law_check(i, message)
                next_steps(i, message)
                with st.container(key=f"actions-{i}", horizontal=True, vertical_alignment="center"):
                    how_sure(i, message, question)
                    flag_button(i, question, message)

# ---- A new message: show it and type out the answer live --------------------
def prepare_files(uploads):
    """Turn attached files into something the AI can read, and skip any that can't be used."""
    files, problems = [], []
    room = MAX_FILES_TOTAL - len(all_documents())
    for upload in uploads:
        if len(files) >= min(MAX_FILES_PER_MESSAGE, room):
            problems.append(f"{upload.name} was skipped: up to {MAX_FILES_PER_MESSAGE} files per message and "
                            f"{MAX_FILES_TOTAL} per conversation.")
            continue
        try:
            files.append((upload.name, to_block(upload.name, upload.getvalue())))
        except FileProblem as e:
            problems.append(str(e))
    return files, problems


resume = st.session_state.pop("resume", None)
if new and not st.session_state.get("province"):
    # First, ask where the person lives (once per conversation); the message waits.
    files, problems = prepare_files(uploads)
    st.session_state["waiting"] = {"text": new, "files": files, "problems": problems}
    st.rerun()
if resume:
    new, files, problems = resume["text"], resume["files"], resume["problems"]
elif new:
    files, problems = prepare_files(uploads)

waiting = st.session_state.get("waiting")
if waiting and not new:
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(safe(waiting["text"]))
        if waiting["files"]:
            file_chips([{"name": name} for name, _ in waiting["files"]])
        st.markdown('<span class="user-msg"></span>', unsafe_allow_html=True)
    with st.chat_message("assistant", avatar=":material/gavel:"):
        st.markdown("**First, which province or territory do you live in?** The law is different in each one.")
        with st.container(key="pills-province", horizontal=True):
            for code, label in PROVINCE_CHOICES:
                st.button(label, key=f"province-{code}", on_click=choose_province, args=(code,))

if new:
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(safe(new))
        if files:
            file_chips([{"name": name} for name, _ in files])
        st.markdown('<span class="user-msg"></span>', unsafe_allow_html=True)
    with st.chat_message("assistant", avatar=":material/gavel:"):
        for problem in problems:
            st.warning(problem, icon=":material/attach_file:")
        reply = reply_to(new, files)
    reply["problems"] = problems
    user = {"role": "user", "content": new, "files": reply.get("documents", [])}
    reply.setdefault("question", new)
    messages += [user, reply]
    autosave(files)
    start_check(len(messages) - 1, reply)
    st.rerun()

# ---- "Get ready for a lawyer" ------------------------------------------------
if any(m["role"] == "assistant" and not m.get("error") for m in messages):
    with st.container(border=True, key="lawyer-box"):
        st.markdown("**Get ready for a lawyer.** A case summary written for a lawyer, paralegal or legal clinic: "
                    "the facts in order, key dates, the legal issues, the laws that apply, and what they'll "
                    "still need from you.")
        ready = st.session_state.get("lawyer_pdf")
        if ready and ready[0] == len(messages):
            st.download_button("Download case summary (PDF)", ready[1], file_name="the-bridge-case-summary.pdf",
                               mime="application/pdf", icon=":material/download:", type="primary")
        elif st.button("Make my case summary", icon=":material/description:"):
            with st.spinner("Writing your case summary..."):
                try:
                    where_from = PROVINCES.get(st.session_state.get("province"), "")
                    pdf = make_pdf(build_summary(messages, lookup, where_from), messages, where_from)
                    st.session_state["lawyer_pdf"] = (len(messages), pdf)
                    st.rerun()
                except anthropic.AnthropicError as e:
                    log_error("lawyer summary", e)
                    st.error(TROUBLE)

footer(compact=True)
