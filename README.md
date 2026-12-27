# Flashcards

A collection of **406 cards** for practising two skills. Can you explain an idea when someone gives you its name? Can you recognise it when nobody does?

## Study a deck

Each prompt opens as a Markdown file. Try answering out loud, then select **Reveal the answer** to compare your reasoning and explore the sources. You can study the entire collection on GitHub.

| Deck | Cards | What to practise |
| --- | ---: | --- |
| [Logical Fallacies](decks/fundamental/logic/logical-fallacies/) | 140 | Diagnose an argument, a cognitive bias or a debate tactic. |
| [Consciousness · Theories and Authors](decks/lead/computational-philosophy/consciousness-theories/) | 166 | Explain a view, its proponents, a concrete example and a serious objection. |
| [Consciousness · Cases and Arguments](decks/lead/computational-philosophy/consciousness-cases/) | 100 | Reason through a thought experiment or decide what a study can establish. |

**Try a card**  ·  [The cafés still trading](decks/fundamental/logic/logical-fallacies/004-case.md)  ·  [Integrated information theory](decks/lead/computational-philosophy/consciousness-theories/003-integrated-information-theory-iit.md)  ·  [The hum of a fridge](decks/lead/computational-philosophy/consciousness-cases/001-case.md)

The two consciousness decks revisit some of the same ideas from opposite directions. They include philosophical positions, experimental models and speculative proposals. A link to a proponent’s work documents the proposal. The evidence for it is a separate question.

## Organisation

The folders follow the skill categories in [Public Notes](https://github.com/danburonline/public-notes#skill-architecture). Each card has one editable Markdown file. [The deck register](decks.json) maps the folders to their study paths and topic headings. Case filenames keep the answer hidden.

## Editing

Use Python 3.10 or newer. The scripts use the standard library. After editing cards or adding a new one, refresh the indexes and run the checks.

```sh
python3 scripts/validate.py --index
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

Validation catches duplicate prompts, malformed cards and missing or malformed source links. Check that each reference opens and supports the claim when you write or revise a card. [AGENTS.md](AGENTS.md) describes the editorial conventions.

## Optional Mochi sync

[Sync instructions](SYNC.md) cover matching existing cards, importing changes, sending edits and keeping local backups. The Git repository stores the study material. Mochi keeps its own review schedule and history.
