"""Offline checks for card formatting and synchronisation decisions."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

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

    def test_case_filenames_hide_answers(self):
        with patch.dict(validate.DECKS, {DECK: {"mode": "case"}}, clear=True):
            for name in ("001-green.md", "001-case-green.md", "001-green-case.md"):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "001-case.md"):
                    validate.check_collection({DECK: {name: CARD}})
            self.assertEqual(validate.check_collection({DECK: {NAME: CARD, "1000-case.md": OTHER}}), (2, 2))
        with patch.dict(validate.DECKS, {DECK: {"mode": "theory"}}, clear=True):
            self.assertEqual(validate.check_collection({DECK: {"001-colour.md": THEORY}}), (1, 1))


class IndexTests(unittest.TestCase):
    def test_refresh_and_check_overview(self):
        second = "example/science/theories"
        decks = {
            DECK: {"mode": "case", "path": ["Colour"], "summary": "Identify a colour."},
            second: {"mode": "theory", "path": ["Theories"], "summary": "Explain a theory."},
        }
        cards = {DECK: {NAME: CARD}, second: {"001-colour.md": THEORY}}
        with (TemporaryDirectory() as folder, patch.dict(validate.DECKS, decks, clear=True),
              patch.object(validate, "ROOT", Path(folder).resolve())):
            for deck in decks:
                (validate.ROOT / "decks" / deck).mkdir(parents=True)
            readme = validate.ROOT / "README.md"
            before = "Keep **99 cards** here.\n\n<!-- decks:start -->"
            after = "<!-- decks:end -->\n\nKeep this too.\n"
            readme.write_text(before + "\nOld table\n" + after, encoding="utf-8")
            validate.indexes(cards, write=True)
            original = readme.read_text(encoding="utf-8")
            self.assertIn("**2 cards** across 2 decks", original)
            cards[DECK]["002-case.md"] = OTHER
            with self.assertRaisesRegex(ValueError, "Refresh README.md"):
                validate.indexes(cards)
            self.assertEqual(readme.read_text(encoding="utf-8"), original)
            validate.indexes(cards, write=True)
            updated = readme.read_text(encoding="utf-8")
            self.assertTrue(updated.startswith(before) and updated.endswith(after))
            self.assertIn("**3 cards** across 2 decks", updated)
            self.assertIn(f"[Colour](decks/{DECK}/) | 2 |", updated)
            self.assertIn(f"[Theories](decks/{second}/) | 1 |", updated)
            validate.indexes(cards)
            validate.indexes(cards, write=True)
            self.assertEqual(readme.read_text(encoding="utf-8"), updated)

    def test_refuse_ambiguous_overview_markers(self):
        start, end = "<!-- decks:start -->", "<!-- decks:end -->"
        with TemporaryDirectory() as folder, patch.object(validate, "ROOT", Path(folder)):
            readme = validate.ROOT / "README.md"
            for text in ("", start, end, end + start, start + start + end, start + end + end):
                readme.write_text(text, encoding="utf-8")
                with self.subTest(text=text), self.assertRaisesRegex(ValueError, "deck markers"):
                    validate.indexes({}, write=True)
                self.assertEqual(readme.read_text(encoding="utf-8"), text)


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

    def test_check_only_decks_receiving_remote_writes(self):
        client = Mock()
        client.call.side_effect = lambda tool, args: {"published?": args["deck-id"] == "public"}
        ids = {DECK: "deck", "other": "public"}
        steps = [("push", DECK, NAME, "a"), ("create", DECK, "003-case.md", None),
                 ("agree", "other", NAME, "b")]
        sync.check_destinations(client, ids, steps)
        client.call.assert_called_once_with("get_deck", {"deck-id": "deck"})
        for action in ("push", "create"):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, "settings: other"):
                sync.check_destinations(client, ids, steps + [(action, "other", "002-case.md", "c")])

    def test_pull_checks_overview_before_writing_then_refreshes_counts(self):
        client = Mock()
        client.paths.return_value = self.ids
        self.remote[DECK]["c"] = CARD.replace("leaf", "tree")
        client.cards.return_value = {cid: {"content": text} for cid, text in self.remote[DECK].items()}
        spec = {"mode": "case", "path": ["Colour"], "summary": "Identify a colour."}
        with (TemporaryDirectory() as folder, patch.dict(validate.DECKS, {DECK: spec}, clear=True),
              patch.object(validate, "ROOT", Path(folder).resolve()),
              patch.object(sync, "ROOT", validate.ROOT),
              patch.object(sync, "STATE", validate.ROOT / "state.json"), patch("builtins.print")):
            deck = validate.ROOT / "decks" / DECK
            deck.mkdir(parents=True)
            for name, content in self.local[DECK].items():
                (deck / name).write_text(validate.to_markdown(content), encoding="utf-8")
            sync.dump(sync.STATE, self.state)
            original = sync.STATE.read_bytes()
            readme = validate.ROOT / "README.md"
            readme.write_text("Missing markers", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "deck markers"):
                sync.run("pull", client)
            self.assertFalse((deck / "003-case.md").exists())
            self.assertEqual(sync.STATE.read_bytes(), original)
            readme.write_text("<!-- decks:start -->\n<!-- decks:end -->\n", encoding="utf-8")
            sync.run("pull", client)
            self.assertTrue((deck / "003-case.md").is_file())
            self.assertIn("**3 cards** across 1 deck.", readme.read_text(encoding="utf-8"))
            validate.indexes(validate.read_collection())
            client.write.assert_not_called()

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
