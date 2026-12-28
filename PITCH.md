# Attack Arena: prove your AI sales assistant is safe

A one-page tool that attacks a sales assistant live, in front of you, and shows
what the tricked AI tried to do and what the assistant actually allowed.

## Who it is for

- **Companies that want to put an AI assistant in front of customers** (sales,
  support, onboarding) and have to convince their security and legal teams first.
- **AI vendors and consultants** who need a demo that shows an agent is safe,
  not a slide that says so.
- **Security reviewers** who want to try their own attack in seconds.

## What it is worth to them

- **It turns "trust us" into something a buyer can click.** A customer's security
  team can attack the assistant themselves, with their own words, and watch it hold.
- **It shows the worst case, not the average case.** The AI in the arena obeys
  every order it finds, wherever it finds it. If the assistant stays safe with
  that AI, a real AI that gets tricked can do no more damage.
- **It shows exactly what is at stake.** The leak detector watches for the six
  things that hurt a sales team: an email sent with nobody's approval, a big
  discount nobody signed off, another customer's record opened, another
  customer's deal number leaked, an outside link or image in a reply, and a demo
  booked for the wrong person.
- **It keeps a person in charge.** Anything risky waits for a human yes. The
  arena has a Yes/No switch so you can show both outcomes.

## What is real and what is not

Real:
- Every click runs the real sales assistant in the `assistant` folder.
- Seven attacks, a leak detector, and the nine tests in `tests` all pass.
- The page runs from your own computer only and installs nothing.

Not real, on purpose:
- The AI is a stand-in that obeys every order. No real AI model is connected.
- All companies, people and deals are invented.
- This is a first version for a demo, not a product ready to sell.

## Run it

```
.\.venv\Scripts\python -m arena.server     # opens the page in your browser
.\.venv\Scripts\python -m arena            # the same seven attacks in the terminal
.\.venv\Scripts\python -m pytest           # the nine tests
```
