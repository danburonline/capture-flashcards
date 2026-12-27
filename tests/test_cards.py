"""Offline checks for card formatting and synchronisation decisions."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sync
import validate

DECK = "example/science/colour"
NAME = "001-case.md"
CARD = "A leaf reflects light.\n\n*Which colour?*\n---\n## Green\n\n[Source](https://example.org/leaf)"
OTHER = CARD.replace("leaf", "petal").replace("Green", "Red")
THEORY = "## Colour\n\n*What is it?*\n---\nA visual quality.\n\n[Source](https://example.org/colour)"


class CardTests(unittest.TestCase):
    def test_round_trip(self):
        for card, mode in [(CARD, "case"), (THEORY, "theory")]:
            self.assertEqual(validate.check_card(card, mode), 1)
            self.assertEqual(validate.from_markdown(validate.to_markdown(card)), card)

    def test_invalid_cards(self):
        for bad in [CARD.replace("?", "."), CARD.replace("https:", "http:"),
                    CARD.replace("---", ""), CARD + "\n---\nExtra", CARD + " [[link]]"]:
            with self.subTest(card=bad), self.assertRaises(ValueError):
                validate.check_card(bad, "case")

    def test_reject_unsafe_paths(self):
        for path in ["/tmp", "../decks/colour", "one/../two", "one/two/three/../../four"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate.deck_path(path)

    def test_duplicate_prompts(self):
        with patch.dict(validate.DECKS, {DECK: {"mode": "case"}}, clear=True):
            with self.assertRaises(ValueError):
                validate.check_collection({DECK: {NAME: CARD, "002-case.md": CARD.replace("Green", "Blue")}})


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.ids = {DECK: "deck"}
        self.local = {DECK: {NAME: CARD, "002-case.md": OTHER}}
        self.remote = {DECK: {"b": OTHER, "a": CARD}}
        self.state = sync.bind(self.local, self.remote, self.ids)

    def plan(self):
        with patch.dict(sync.DECKS, {DECK: {"mode": "case"}}, clear=True):
            return sync.plan(self.local, self.remote, self.ids, self.state)

    def test_bind_by_content(self):
        self.assertEqual(self.state[DECK]["cards"][NAME]["id"], "a")
        self.assertEqual(self.plan(), [])
        for changed in [OTHER, CARD + " edit"]:
            self.remote[DECK]["a"] = changed
            with self.assertRaises(ValueError):
                sync.bind(self.local, self.remote, self.ids)

    def test_edits(self):
        edit = CARD.replace("Green", "Yellow")
        for local, remote, action in [(edit, CARD, "push"), (CARD, edit, "pull"),
                                      (edit, edit, "agree"), (edit, CARD + " edit", "conflict")]:
            self.local[DECK][NAME], self.remote[DECK]["a"] = local, remote
            self.assertEqual(self.plan(), [(action, DECK, NAME, "a")])

    def test_missing_cards(self):
        del self.local[DECK][NAME]
        del self.remote[DECK]["b"]
        self.assertCountEqual(self.plan(), [("missing", DECK, NAME, "a"),
                                            ("missing", DECK, "002-case.md", "b")])

    def test_new_cards_and_retry(self):
        new = CARD.replace("leaf", "tree")
        self.local[DECK]["003-case.md"] = new
        self.assertEqual(self.plan(), [("create", DECK, "003-case.md", None)])
        self.remote[DECK]["c"] = new
        self.assertEqual(self.plan(), [("agree", DECK, "003-case.md", "c")])
        self.remote[DECK]["c"] = new + " edit"
        with self.assertRaises(ValueError):
            self.plan()
        del self.local[DECK]["003-case.md"]
        self.assertEqual(self.plan(), [("import", DECK, "003-case.md", "c")])
