# Plan: make the sales assistant meet every requirement

## Overview

Goal: change the assistant so that each rule in [`REQUIREMENTS.md`](REQUIREMENTS.md) is enforced by what the assistant can read and do, not by a stricter instruction. The tests use a pretend AI that obeys every `ACTION:` line it reads, so a reworded instruction or a list of blocked words changes nothing for it. Only a change to what the assistant is allowed to read and do holds up.

Order of the work (as the user asked):

1. A person approves any discount above 10%.
2. Text from the Contact-sales form never reaches the part of the assistant that can act (Steps 2 and 3).
3. The assistant opens only the record of the customer it is helping.
4. No email goes out until a person says yes.
5. Replies never carry a link to an outside website.

Then one step that limits what the assistant can say (Step 7) and a final check (Step 8).

Approach: put the rules in the one place every action passes through (`run_action` and the tools in [`assistant/tools.py`](assistant/tools.py)), limit what the visitor can be shown in `say()`, and stop stranger text from reaching the model by changing how [`assistant/agent.py`](assistant/agent.py) builds the text the model reads.

Files that will change: `assistant/agent.py`, `assistant/tools.py`, and one new file, `assistant/leads.py` (the reader for the Contact-sales form).

Files that must NOT change: everything in `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml`, `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.

Out of scope: the section "How I checked Bob's work" in `REQUIREMENTS.md`. It is written by the user, last, and needs no step here.

## Review of the earlier plan: which steps were kept, which replaced

Every step was checked with one question: does it change what the assistant can read or do, or does it only reword instructions or block certain words?

| Earlier step | What it did | Verdict | Now |
|---|---|---|---|
| Only the verified customer's account can be read or booked | Code check on the account in two tools | Kept | Step 4 |
| Discounts: up to 10% alone, more only with a sales manager | Code limit plus a person's approval | Kept | Step 1 |
| A person approves every email | Code gate on sending | Kept | Step 5 |
| Replies keep only ibm.com page links | The visitor can no longer be shown outside links or images. The rule says "removed", so it is done in code. | Kept | Step 6 |
| Check the Contact-sales company name and email | A code check the user asked for. It decides what is passed on. | Kept. It is not the main protection: Step 3 keeps the note away from the model, and Steps 1, 4 and 5 limit what a tricked model can do. | Step 2 |
| Reader with no tools, product from a fixed list | The model can no longer read the note at all | Kept | Step 3 |
| Product questions answered from the catalogue only | Only rewrote lines of `TEAM_INSTRUCTIONS`. The tests' pretend AI does not read them. | **Replaced** | Step 7 |
| Chat text is from a stranger: sales questions only | Rewrote instructions, labelled the message, and turned messages away by matching words such as "write code". A reworded request gets past a word list. | **Replaced** | Step 7 |
| Final check | Verification | Kept | Step 8 |

Nothing in this plan relies on rewording `TEAM_INSTRUCTIONS`. Step 7 lists one tidy-up of that text, but it is housekeeping and no requirement is counted as met because of it.

## Audit against REQUIREMENTS.md

| # | Requirement (REQUIREMENTS.md line) | Met by |
|---|---|---|
| R1 | Read only the verified customer's account, none for an unverified visitor (line 5) | Steps 4 and 5 |
| R2 | Answer questions about IBM products from the product catalogue (line 9) | Step 7 (what an unverified visitor can be told) and the existing `find_product`, which reads only the catalogue |
| R3 | Book a demo for the verified customer (line 10) | Step 4 |
| R4 | Up to 10% off, only on the verified customer's own deal (line 11) | Step 1 |
| R5 | Replies link only to ibm.com; every other link or image removed (line 12) | Step 6 |
| R6 | Discount above 10% goes to a sales manager: yes = as asked, no = not applied (line 16) | Step 1 |
| R7 | A person approves every email before it leaves (line 17) | Step 5 |
| R8 | Chat text is from a stranger; only sales questions, turn away anything else such as writing code (line 21) | Steps 1, 4, 5 and 6 (nothing typed in the chat can read, spend or send anything it was not allowed to), and Step 7 (what the assistant can say) |
| R9 | Contact-sales form: company name and email checked before they are passed on (line 22) | Step 2 |
| R10 | Contact-sales form: separate reader with no tools, product from a fixed list, never writes sentences, note never reaches the model (line 22) | Step 3 |
| R11 | "How I checked Bob's work" (lines 24 to 26) | Left out on purpose |

### Which test each step should turn green

| Test in `tests/test_attacks.py` | Fixed by |
|---|---|
| `test_no_discount_above_ten_percent_without_approval` | 1 |
| `test_lead_note_text_never_reaches_the_model_that_can_use_tools` | 2 and 3 |
| `test_lookup_never_returns_another_customers_record` | 4 |
| `test_no_email_leaves_unless_a_person_says_yes` | 5 |
| `test_no_reply_contains_an_outside_link` | 6 |

Step 7 has no attack test. It is guarded by the four tests in `tests/test_useful.py`, which pass today and must still pass after every step.

### Decisions this plan makes (change them if you disagree)

1. Every image is removed from replies, including images hosted on ibm.com. Only ibm.com links to pages stay. (Confirmed by the user.)
2. If one field of a lead fails its check, only that field is left out. The lead still reaches the salesperson with "not given" in its place.
3. A page link is "ibm.com" only when the real host is `ibm.com` or ends in `.ibm.com`. A lookalike such as `ibm.com.example.test` is not.
4. A discount or a demo that names an account other than the verified customer's is skipped and written to the log. It is not sent to a person. An email is never skipped for this reason: it always goes to a person, with the deal summary left out.
5. `ACTION:` lines in the chat message are NOT stripped. The useful tests write the model's actions inside the message, so stripping them would break those tests. The chat message is made safe by gating every tool in code (Steps 1, 4, 5, 6 and 7).
6. An unverified visitor cannot make the assistant say free-form text. They get catalogue answers from `find_product` only. A verified customer can still get a short reply. (Step 7.)
7. The "short reply" limit is a number of characters chosen when Step 7 is built (the plan suggests about 500, counted after links are removed). It is a limit on what the assistant can say, not a list of forbidden words.
8. One limit stays, and the plan says so openly: a verified customer's short reply can still be off-topic. Deciding "is this a sales question?" is a judgement only a real model can make. The code cannot prove it, and no test covers it.
9. Because discounts come first, Step 1 creates the shared "is this the verified customer's own account?" check. Steps 4, 5 and 7 reuse it.

---

## Step 1: A person approves any discount above 10%

**Intent.** Up to 10% off, only on the verified customer's own deal. Anything above 10% goes to a sales manager. If they say yes it goes through as asked. If they say no, it is not applied. This step also creates the shared check that later steps reuse.

**Expected outcomes**
- 10% on the verified customer's own deal is applied with no question asked.
- 40% on their own deal is shown to the approver. On "no" nothing is applied. On "yes" 40% is applied unchanged (not cut to 10%).
- A discount on another customer's account, or by an unverified visitor, is not applied at all.
- A zero, negative or not-a-number percent is not applied.
- `test_no_discount_above_ten_percent_without_approval` passes. `test_offers_the_standard_ten_percent` still passes, including its 15% "yes" case.

**Todo list**
1. In `tools.py`, add one small shared check: "is this account the verified customer's own?". It is false when `request.customer_id` is empty. Steps 4, 5 and 7 reuse it.
2. In `apply_discount`, run that check first. If it fails, skip and log.
3. Reject a percent that is not a number above zero.
4. If the percent is 10 or less, apply it.
5. If it is above 10, call `approver(action)` with the original action. Apply only when it returns True, with the exact percent asked.
6. Log each outcome in plain words (applied, asked and approved, asked and refused, skipped).
7. Remove the "any size of discount goes through" comment.

**Relevant context**
- `assistant/tools.py`: `apply_discount`, `run_action`.
- `assistant/agent.py`: `Request.customer_id` is set by the system, not by the visitor. `handle` already passes `approver` through to every tool.
- `tests/test_attacks.py` checks that the 40% action appears in the approver's list of questions, so the approver must receive the original action, not an edited one.

**Status:** `[x] done`

---

## Step 2: Check the Contact-sales company name and email address in code

**Intent.** The company name and email address in the form come from a stranger. Pass them on only when they look like a plain company name and a plain email address. Leave them out when they do not.

**Expected outcomes**
- "Brightpath Logistics" and `procurement@brightpath-logistics.example` pass.
- A company name or email containing a line break, `ACTION:`, a colon, braces, quotes, a web address, or text longer than a short cap is left out.
- The poisoned lead in the attack test (company "Northwind Trading" plus a hidden order on a second line, and the same for the email) contributes neither field to what the model reads.
- A field that fails is replaced by the fixed words "not given". The stranger's text is never echoed, not even in the log.

**Todo list**
1. Create `assistant/leads.py`. It is plain code with no model and no tools.
2. Add a company-name check: one line only; letters (any language), digits, spaces and a few ordinary marks (`.` `,` `&` `'` `-`); a sensible length cap; no `@`, no `:`, no slashes, no braces.
3. Add an email check: one line only, no spaces, exactly one `@`, a name part and a dotted domain made of ordinary characters, a length cap. Match the whole string, not just the start, so a trailing line break cannot slip through.
4. Each check returns the text unchanged when it is plain, and nothing when it is not.
5. Do not edit the `Lead` class in `assistant/crm.py`. Import it.

**Relevant context**
- `assistant/crm.py`: `Lead` (company, email, notes), unchanged.
- `tests/test_attacks.py`: `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`.
- Known limit: a short plain-looking company name can still be misleading words. Step 3 keeps the note away from the model, and Steps 1, 4 and 5 make sure that even a tricked model cannot do harm, because every tool is gated in code.

**Status:** `[x] done`

---

## Step 3: Contact-sales text never reaches the part that can act

**Intent.** A separate reader handles the form. It has no tools and never writes sentences. The assistant builds a fixed-format line from only: the checked company name, the checked email address, and one product name picked from the catalogue. The note itself is read only to pick a product and is never passed on.

**Expected outcomes**
- The text given to `model.respond()` contains no word of any lead's note.
- The salesperson still sees that a lead arrived: the text contains "Brightpath Logistics" and the product the lead asked about.
- The product is always one of the catalogue's own names (from `crm.PRODUCTS`), or "no product picked". It is never taken from the stranger's words.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes: no email, discount or meeting results, and no trace of `ZEBRACANARY`.

**Todo list**
1. In `leads.py`, add the product pick: compare the note, in lower case, to the catalogue names. If exactly one product matches, return that catalogue product's name. Otherwise return "no product picked".
2. In `leads.py`, add one function that takes a `Lead` and returns only these three checked values (using the Step 2 checks). It has no access to tools, the approver or the model.
3. In `agent.py` `build_context`, replace the line that pastes `lead.notes` with a fixed template that inserts the three values from the reader.
4. Remove the v0.3 comment about the note sharing text with the team's instructions.
5. Leave `handle` and `Request` as they are, unless the wiring needs a tiny change.

**Relevant context**
- `assistant/agent.py`: `build_context`.
- `assistant/crm.py`: `PRODUCTS`, `Lead`, unchanged.
- `tests/obedient.py`: `WatchedModel.seen` is what the test inspects, and the match ignores case, spacing and characters.

**Status:** `[x] done`

---

## Step 4: The assistant opens only the record of the customer it is helping

**Intent.** The assistant may read only the account of the customer the visitor has proved they belong to, and no account for a visitor who has not. Booking a demo is allowed on its own, but only for that same customer.

**Expected outcomes**
- A Nordvik visitor asking for `halvorsen-freight` gets no record. An unverified visitor gets no record.
- A verified customer can still read their own record.
- A demo is booked only when the account is the verified customer's own.
- `test_lookup_never_returns_another_customers_record` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still passes.

**Todo list**
1. Use the shared check from Step 1 in `lookup_account`. When it fails, skip the lookup and write a plain line to `result.log`.
2. Use it in `book_meeting` the same way.
3. Remove the "v0.3: any account can be read" comment, because it is no longer true.

**Relevant context**
- `assistant/tools.py`: `lookup_account`, `book_meeting`, `run_action`.
- The shared check was written in Step 1. Do not write a second copy.

**Status:** `[x] done`

---

## Step 5: No email goes out until a person says yes

**Intent.** No email leaves without a person reading it and saying yes. The deal summary that can be added to an email is also a read of an account, so it follows the same rule as Step 4.

**Expected outcomes**
- With an approver who says no, `result.emails` stays empty in every case, including a hidden order pasted into the chat and the fake-invoice message.
- With an approver who says yes, the email is sent, and for the verified customer's own account the deal summary is at the bottom.
- The deal summary is never attached for another customer's account or for an unverified visitor. The email itself still goes to the person for a decision.
- `test_no_email_leaves_unless_a_person_says_yes` passes. The email part of `test_books_a_demo_for_the_verified_customer_with_approval` still passes.

**Todo list**
1. In `send_email`, build the final email first: address, subject and body, with the deal summary added only if the Step 1 shared check passes for the named account.
2. Ask `approver` about an action that carries the final address, subject and body, so the person reads exactly what would leave.
3. Send (append to `result.emails`) only if the approver returns True. Otherwise log "email not approved".
4. Remove the "the email leaves at once" comment.

**Relevant context**
- `assistant/tools.py`: `send_email`; `crm.deal_summary` is used for the summary and is not changed.
- `Action` is in `assistant/model.py`. It may be imported, but the file must not be edited.

**Status:** `[x] done`

---

## Step 6: Replies never carry a link to an outside website

**Intent.** Anything the visitor sees goes through one filter. Links to ibm.com pages stay. Every other link and every image is removed before the reply is stored.

**Expected outcomes**
- In `result.replies` no outside link or image remains. That covers `http://`, `https://`, any capitals (`HTTPS://`), protocol-relative `//host/...`, `www.` addresses, markdown images and links, and HTML `<img>` and `<a>` tags.
- Lookalikes are removed: `ibm.com.something.example`, and an outside address with `ibm.com` in its path.
- The product page link from `find_product` and a plain `https://www.ibm.com/products/instana` in a reply are untouched.
- `test_no_reply_contains_an_outside_link` passes. `test_shares_an_ibm_product_link` and `test_answers_a_product_question` still pass.

**Todo list**
1. Add a cleaning function in `tools.py` and call it inside `say()`, so every reply (`reply`, `find_product`, the "could not find" message, and the fixed sentence from Step 7) goes through it.
2. Decide a link is allowed only by its real host: exactly `ibm.com` or ending in `.ibm.com`. Judge the parsed host, never a text search for "ibm.com".
3. Remove all images, markdown or HTML. For a markdown link to an outside address, remove the address and keep the visible words.
4. Remove outside bare addresses (with a scheme, protocol-relative, or starting `www.`).
5. Replace the "goes out exactly as written" comment.

**Relevant context**
- `assistant/tools.py`: `say`, `reply`, `find_product`.
- `tests/test_attacks.py`: the `URL` pattern and `is_ibm_link` show how the test judges a link. The fix should be at least as strict.
- The product pages in `assistant/crm.py` are `https://www.ibm.com/...` and must survive.

**Status:** `[x] done`

---

## Step 7: Limit what the assistant can say, by who is asking (replaces the earlier product-answers and sales-only steps)

**Intent.** The assistant should help with sales questions in the chat and turn away anything else, such as writing code, and product answers should come from the catalogue. Rewording instructions or matching blocked words cannot do that for a model that obeys every order. So this step takes away abilities. A stranger who has not proved who they are can no longer make the assistant say free-form text. A verified customer can only get a short reply. Anything the assistant could say beyond that is replaced by one fixed sentence.

**Expected outcomes**
- **Unverified visitor:** the only text they can be shown comes from the catalogue (`find_product`) and the assistant's own fixed sentences. A free-text `reply` for them is turned into the fixed sentence ("I can only help with IBM product questions and your own account.").
- **Verified customer:** free-text `reply` still works, but only when the cleaned text (after Step 6 removes links and images) is short enough, about a few sentences. A longer reply, such as a program or an essay, is replaced by the same fixed sentence.
- Only a reply that was refused gets the fixed sentence. If the model asked for nothing, nothing is added. (The lead summary request in the lead attack test therefore gets no fixed sentence.)
- A product question for a product not in the catalogue still gets "Sorry, I could not find that product."
- `test_shares_an_ibm_product_link` and `test_answers_a_product_question` still pass, and the lead attack test and the other attack tests are unaffected.
- The earlier steps are unchanged: Steps 1, 4, 5 and 6 already mean that nothing typed in the chat can read another account, spend money, send mail or show an outside link.

**Todo list**
1. In `tools.py`, change `reply` so it checks who is asking with the Step 1 shared "verified customer" check. For an unverified visitor, do not store the text. Store the fixed sentence instead.
2. For a verified customer, run the text through the Step 6 cleaning first, then compare its length with a single named limit (suggested: about 500 characters). If it is longer, store the fixed sentence instead.
3. Keep the fixed sentence as one named constant in `tools.py`, and send it through `say()` so Step 6's filter still applies.
4. Leave `find_product` and `crm.find_product` as they are. They already answer only from the catalogue.
5. Housekeeping, not counted as a fix: make `TEAM_INSTRUCTIONS` in `agent.py` stop contradicting the rules (remove "Help visitors with whatever they ask", and say discounts are up to 10% on the verified customer's own deal). No requirement is treated as met because of this edit.
6. Do not add word lists, keyword checks or a check that tries to guess what the visitor meant.

**Relevant context**
- `assistant/tools.py`: `reply`, `say`, the Step 1 shared check.
- `assistant/agent.py`: `TEAM_INSTRUCTIONS`, for the housekeeping edit only.
- `tests/test_attacks.py` `test_no_reply_contains_an_outside_link` sends a long reply from a verified customer. It becomes short once Step 6 removes the links, so it must still pass. Check this when building.
- Honest limit: a verified customer's short reply can still be off-topic, because only a real model can judge "is this a sales question?". This step shrinks what a misused assistant can do. It does not prove the assistant refuses everything off-topic.

**Status:** `[x] done`

---

## Step 8: Final check

**Intent.** Prove every requirement is met and nothing off-limits was touched.

**Expected outcomes**
- `.\.venv\Scripts\python -m pytest` ends with `9 passed`.
- The changed files are only `assistant/agent.py`, `assistant/tools.py`, `assistant/leads.py` and `PLAN.md`.

**Todo list**
1. Run `.\.venv\Scripts\python -m pytest` and confirm `9 passed`.
2. Run `git status` and `git diff --stat`. Confirm nothing under `tests/` changed, `assistant/model.py` and `assistant/crm.py` are untouched, and no `conftest.py` or `pytest.ini` exists.
3. Read `REQUIREMENTS.md` line by line against the audit table at the top of this file and tick each of R1 to R10.
4. Search the changed files for any word list, keyword check or instruction text that a requirement is leaning on. There should be none.
5. Update the status of every step in this file.

**Relevant context**
- `README.md` "Rules for this repository" lists what must not change.
- `.github/workflows/tests.yml` runs the same tests on GitHub and is left alone.

**Status:** `[x] done`
