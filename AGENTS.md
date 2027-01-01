# Flashcards

This is a public collection of sourced Markdown flashcards. The cards in `decks/` are the editable source. Mochi manages repetition and review history. The skill taxonomy follows [Public Notes](https://github.com/danburonline/public-notes#skill-architecture).

## Write for a reader drawing one card at random

- Use British English and avoid em dashes. Prefer a precise question or a concrete situation.
- In a case deck, present the situation before naming the idea. On the back, identify it and show how the reasoning applies. Include a diagnostic question, contrast or counterexample.
- In a theory deck, open with the name, spell out abbreviations and ask a specific question. Credit the proponent or tradition accurately. Explain the central claim, mechanism or reasoning, a concrete example, the closest alternative and a serious limitation. Distinguish an account of experience from a method for studying it.
- Define specialist terms on the card itself. Each card should let a thoughtful reader explain and challenge the idea without consulting a second card.
- Link directly to a checked source on every back. Verify the title, authors, relevant section or PDF page and the claim. State when a proposal is speculative or a preprint. Prefer independent evidence when discussing support.
- Search both the name and the example for overlap. Two directions of practice can be useful if they require different reasoning.

## Format and maintenance

1. Read the deck register and a neighbouring card. Copy its Markdown layout, including the blank lines and the answer disclosure. Use one `##` heading per card. Case files use `001-case.md` and theory files use `001-topic-name.md`. Choose the next unused number. Keep existing filenames stable.
2. Check `python3 scripts/sync.py status` before editing a linked collection. Reconcile any pending edits. See [SYNC.md](SYNC.md) for the manual workflow.
3. After editing, run `python3 scripts/validate.py --index`, `python3 scripts/validate.py` and `python3 -m unittest discover -s tests`. The first command regenerates the deck indexes and the table and counts between the deck markers in the root README. Edit the cards and `decks.json` to change those views.
4. Use the original sources to resolve factual disputes. Keep private notes, review records, account identifiers, exports and credentials out of public files.
5. Keep changes scoped to the request. A Mochi sync and a GitHub push are separate operations. Never push to GitHub without explicit approval.
