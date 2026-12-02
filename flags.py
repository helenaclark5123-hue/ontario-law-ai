"""Keep flagged answers somewhere permanent: a Google Form, whose responses
collect in a Google Sheet. (Streamlit Cloud wipes logs/flags.jsonl whenever the
app restarts, so that file only works on my computer.)

Setup: make a Google Form with 5 "Paragraph" questions, in this order:
  1. Question  2. Search used  3. Answer  4. Sections  5. Comment
Use the form's "Get pre-filled link" (type anything in each box), and put the
link in Streamlit Secrets (and/or .env on my computer) as FLAGS_FORM_URL. The
link is kept out of the code so it isn't public on GitHub.

The form's answers are matched to its questions by order, so keep that order.
"""

import os
import re

import requests

FIELDS = ("question", "searched", "answer", "sections", "comment")
MAX_CHARS = 20000  # stays well under Google Forms' limit for one answer


def form_url():
    """The pre-filled link from Streamlit Secrets, or from .env on my computer."""
    try:
        import streamlit as st
        url = st.secrets.get("FLAGS_FORM_URL")
    except Exception:  # no secrets file on my computer
        url = None
    return url or os.environ.get("FLAGS_FORM_URL", "")


def parse_form(url):
    """('.../formResponse', ['entry.123', ...]) from a pre-filled link, or None if it isn't one."""
    match = re.match(r"(https://docs\.google\.com/forms/d/e/[\w-]+)/viewform", url or "")
    entries = re.findall(r"(entry\.\d+)=", url or "")
    if not match or len(entries) < len(FIELDS):
        return None
    return match.group(1) + "/formResponse", entries[:len(FIELDS)]


def send_to_form(record, url=None, post=requests.post):
    """Send one flag to the Google Form. Returns True if it was accepted.
    Never raises: a failed send must not break the website."""
    form = parse_form(url if url is not None else form_url())
    if not form:
        return False
    action, entries = form
    data = {}
    for entry, field in zip(entries, FIELDS):
        value = record.get(field, "")
        if isinstance(value, list):
            value = "; ".join(value)
        data[entry] = str(value)[:MAX_CHARS]
    try:
        response = post(action, data=data, timeout=10)
        return response.status_code == 200
    except requests.RequestException:
        return False
