"""People: more than one person on one Deck, each with a role.

Who is at this terminal: DECK_USER, else config "me", else "max". Roles live in the shared state (s["people"]), so
every machine agrees on them:

    owner   Max's switches (andon clear, undo, protect, weed --yes, ...), and adds or removes people
    member  everything else: tasks, notes, strings, handoffs
    viewer  reads only: any change to the state is refused

With nobody listed, the one person is an owner: Deck works for one person as before. The first person added must be
an owner, and the last owner cannot be removed; one who is alone on the list can end it with --yes. A Claude session
acts for the person who started it, so it gets that person's role (and is still never let through an owner's switch:
runner.is_agent()).

This is a rule for people who trust each other, not a lock against an attacker: identity is a name on the machine.
What guards shared state is who may push to the deck-state branch (GitHub's own permissions).
"""
import os
import unicodedata

from deck.base import store

ROLES = ("owner", "member", "viewer")


def same(name: str) -> str:
    """A name as it is compared: a Mac may write the accent of josé as a sign of its own, a PC inside the letter."""
    return unicodedata.normalize("NFC", name.strip().lower())


def listed(people: dict, name: str) -> str:
    """The name as the list has it (an older Deck wrote it as it was typed), else as it would be added."""
    name = same(name)
    return name if name in people else next((k for k in people if same(k) == name), name)


def me() -> str:
    return same(os.environ.get("DECK_USER") or store.config().get("me") or "max")


def role(s: dict, name: str | None = None) -> str:
    people = s.get("people") or {}
    if not people:
        return "owner"
    return people.get(listed(people, name or me()), "viewer")  # someone not listed on a shared Deck may look, not change


def may_change(s: dict, op: str) -> str:
    """'' when this person may make the change op, else why not."""
    r = role(s)
    if r == "viewer":
        return f"{me()} is a viewer on this Deck: changes are refused (an owner runs deck people add {me()} member)"
    if op in ("person_set", "person_del") and r != "owner" and s.get("people"):
        return f"only an owner changes who is on this Deck ({me()} is a {r})"
    return ""


def is_owner(s: dict) -> bool:
    return role(s) == "owner"


def lines(s: dict) -> list:
    people = s.get("people") or {}
    if not people:
        return [f"one person ({me()}, owner); deck people add NAME ROLE adds more (first: an owner)"]
    mine = listed(people, me())
    return [f"{'*' if n == mine else ' '} {n:16} {r}" for n, r in sorted(people.items())]
