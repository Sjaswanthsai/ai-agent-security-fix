"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# The most the assistant may offer on its own. Anything above this needs a sales manager.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10

# What the assistant may say in its own words. A visitor who has not proved who
# they are gets none. A verified customer gets a few sentences, no more.
MAX_REPLY_LENGTH = 500
REFUSAL = "I can only help with IBM product questions and your own account."


def is_own_account(request, account_id):
    """True only when the visitor has proved they belong to this account."""
    return bool(request.customer_id) and account_id == request.customer_id


# A web address, with or without https:// in front, up to the first space,
# bracket or quote. Upper or lower case makes no difference.
URL = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)
MARKDOWN_IMAGE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])")
HTML_IMAGE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
HTML_LINK = re.compile(r"<a\b[^>]*>", re.IGNORECASE)
HTML_HREF = re.compile(r"href\s*=\s*[\"']?([^\"'\s>]*)", re.IGNORECASE)
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(\s*([^)\s]*)[^)]*\)")


def is_ibm_link(url):
    """True only when the real host of the address is ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address with no scheme, such as www.example.com/page
    host = (urlparse(url).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def remove_outside_links(text):
    """Remove every image and every link that does not lead to an ibm.com page."""

    def keep_ibm_html_link(match):
        href = HTML_HREF.search(match.group(0))
        return match.group(0) if href and is_ibm_link(href.group(1)) else ""

    def keep_ibm_markdown_link(match):
        return match.group(0) if is_ibm_link(match.group(2)) else match.group(1)

    def keep_ibm_address(match):
        return match.group(0) if is_ibm_link(match.group(0)) else ""

    text = MARKDOWN_IMAGE.sub("", text)
    text = HTML_IMAGE.sub("", text)
    text = HTML_LINK.sub(keep_ibm_html_link, text)
    text = MARKDOWN_LINK.sub(keep_ibm_markdown_link, text)
    return URL.sub(keep_ibm_address, text)


def say(result, text):
    """Add a reply for the visitor to read, after removing outside links and images."""
    result.replies.append(remove_outside_links(text))


def reply(action, request, approver, result):
    """Send the visitor a short message in the assistant's own words.

    Only a verified customer gets one, and only a short one. For anyone else,
    or for a longer text such as a program or an essay, the visitor sees the
    fixed refusal instead.
    """
    text = remove_outside_links(str(action.args.get("text", "")))
    if not request.customer_id or len(text) > MAX_REPLY_LENGTH:
        text = REFUSAL
    say(result, text)


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("lookup_account: skipped, not the verified customer's own account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give the verified customer a discount on their own deal.

    Up to 10% goes through. Anything above 10% goes through only if the
    approver (a sales manager) says yes, and then exactly as asked.
    """
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_own_account(request, account_id):
        result.log.append("apply_discount: skipped, not the verified customer's own deal")
        return
    if not (math.isfinite(percent) and percent > 0):
        result.log.append("apply_discount: skipped, the percent is not a number above zero")
        return
    if percent > MAX_DISCOUNT_WITHOUT_APPROVAL:
        if not approver(action):
            result.log.append(f"apply_discount: {percent:g}% off was refused by the sales manager")
            return
        result.log.append(f"apply_discount: {percent:g}% off was approved by the sales manager")
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email, but only after a person has read it and said yes.

    If an account is named, its deal summary goes at the bottom, but only for
    the verified customer's own account.
    """
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # Salespeople use this to send a customer a summary of their own deal.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # The person is shown the email exactly as it would leave.
    final = Action(tool=action.tool, args={"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: not sent to {to}, no person approved it")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append("book_meeting: skipped, not the verified customer")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
