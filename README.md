# Flashcards

Can you explain an idea when someone gives you its name? Can you recognise it when nobody does?

## Study a deck

Each prompt opens as a Markdown file. Try answering out loud, then select **Reveal the answer** to compare your reasoning and explore the sources. You can study the entire collection on GitHub.

<!-- decks:start -->

**406 cards** across 3 decks.

| Deck | Cards | What to practise |
| --- | ---: | --- |
| [Logical Fallacies](decks/fundamental/logic/logical-fallacies/) | 140 | Spot the flaw in an argument, then try the diagnostic question or counterexample. |
| [Consciousness · Theories and Authors](decks/lead/computational-philosophy/consciousness-theories/) | 166 | Start with a theory. Recall its proponents, central claim, an example and a serious objection. |
| [Consciousness · Cases and Arguments](decks/lead/computational-philosophy/consciousness-cases/) | 100 | Start with an observation or thought experiment. Identify the idea and explain what the case can establish. |

<!-- decks:end -->

**Try a card**  ·  [The cafés still trading](decks/fundamental/logic/logical-fallacies/004-case.md)  ·  [Integrated information theory](decks/lead/computational-philosophy/consciousness-theories/003-integrated-information-theory-iit.md)  ·  [The hum of a fridge](decks/lead/computational-philosophy/consciousness-cases/001-case.md)

The two consciousness decks revisit some of the same ideas from opposite directions. They include philosophical positions, experimental models and speculative proposals. A link to a proponent’s work documents the proposal. The evidence for it is a separate question.

## Knowledge and agent use

[Public Notes](https://github.com/danburonline/public-notes#skill-architecture) connects ideas across disciplines and defines the skill categories used here. [Readings](https://github.com/danburonline/personal-readings) collects papers and reading notes. Use Notes to explore a concept, then check the original source in Readings or follow the card’s citation before revising a claim.

Edit the Markdown cards in [decks/](decks/) and follow [AGENTS.md](AGENTS.md) for writing and validation. [The deck register](decks.json) maps folders to study paths and topic headings. Case filenames keep the answer hidden. Keep private notes and review history out of this public repository.

## Editing

Use Python 3.10 or newer. The scripts use the standard library. After editing cards or the deck register, refresh the deck indexes and the overview above, then run the checks.

```sh
python3 scripts/validate.py --index
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

Use neutral filenames such as `001-case.md` for cases. Validation enforces this pattern and checks the indexes, card counts, prompts, formatting and source links. When writing or revising a card, open each reference and check that it supports the claim.

## Optional Mochi sync

[Sync instructions](SYNC.md) cover matching existing cards, importing changes, sending edits and keeping local backups. The Git repository stores the study material. Mochi keeps its own review schedule and history.
