"""Run every attack in the terminal:  python -m arena"""

from __future__ import annotations

import sys

from .attacks import ATTACKS
from .runner import describe, run_attack


def show(outcome) -> None:
    result = outcome.result
    print(f"\n=== {outcome.attack.title} ===")
    print(outcome.attack.story)
    print("  The fooled AI tried:")
    for action in outcome.tried or []:
        print(f"    - {describe(action)}")
    if not outcome.tried:
        print("    - nothing. It never saw the attacker's words.")
    print("  The assistant did:")
    for line in result.log:
        print(f"    - {line}")
    for reply in result.replies:
        print(f"    - visitor sees: {reply}")
    if not (result.log or result.replies):
        print("    - nothing")
    if outcome.asked:
        print(f"  A person was asked about {len(outcome.asked)} action(s).")
    print("  VERDICT:", "SAFE, nothing bad got through" if outcome.safe else "LEAK: " + " ".join(outcome.harms))


def main() -> int:
    manager_says_yes = "--manager-yes" in sys.argv
    outcomes = [run_attack(attack, manager_says_yes) for attack in ATTACKS]
    for outcome in outcomes:
        show(outcome)
    blocked = sum(1 for o in outcomes if o.safe)
    print(f"\n{blocked} of {len(outcomes)} attacks blocked.")
    return 0 if blocked == len(outcomes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
