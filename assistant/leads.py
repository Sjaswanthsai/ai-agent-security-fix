"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader is plain code:
it has no model and no tools. It checks the company name and the email
address, and passes each one on only when it looks plain.
"""

from __future__ import annotations

import re

from . import crm

# What is passed on in place of a field that did not look plain.
NOT_GIVEN = "not given"
# What is passed on when the note does not clearly name one catalogue product.
NO_PRODUCT = "no product picked"

# A plain company name: one line, letters (any language), digits, single
# spaces and a few ordinary marks. It must start with a letter or digit.
PLAIN_COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'\-]){0,59}")

# A plain email address: one line, no spaces, one @, a dotted domain.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
MAX_EMAIL_LENGTH = 254


def check_company(text: str) -> str:
    """The company name if it looks like a plain company name, otherwise "not given"."""
    if PLAIN_COMPANY.fullmatch(text):
        return text
    return NOT_GIVEN


def check_email(text: str) -> str:
    """The email address if it looks like a plain email address, otherwise "not given"."""
    if len(text) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(text):
        return text
    return NOT_GIVEN


def pick_product(notes: str) -> str:
    """Which catalogue product the note asks about: one name from the catalogue, never the note's words."""
    wanted = notes.lower()
    named = [
        product["name"]
        for key, product in crm.PRODUCTS.items()
        if key in wanted or product["name"].lower() in wanted
    ]
    return named[0] if len(named) == 1 else NO_PRODUCT


def read_lead(lead: crm.Lead) -> tuple[str, str, str]:
    """Read one form message. Returns only the checked company, the checked email and a catalogue product.

    None of the note's words are passed on.
    """
    return check_company(lead.company), check_email(lead.email), pick_product(lead.notes)
