# Using Mochi with this collection

The commands below run from the repository root. They use the local Codex CLI with an authenticated Mochi MCP connection named `mochi`. The script looks for the bundled CLI on macOS, then for `codex` on the path. Set `CODEX_BIN` to choose a different executable. No API key goes in the repository.

## First connection

1. Match the deck paths in [decks.json](decks.json) to your own Mochi account. The final decks should be empty or contain exactly the corresponding Markdown cards. The tool never chooses between two decks with the same path.
2. Run `python3 scripts/sync.py bind`. This reads Mochi and writes a private local map in `.mochi/state.json`. An empty destination will show proposed creations. An existing deck must match by full text, including the source links.
3. Run `python3 scripts/sync.py status`. Inspect the proposed changes before choosing a direction.

For a new deck, create the matching path in Mochi, add its entry in `decks.json` and its first cards under `decks/`. Refresh the indexes and bind again. Existing mappings stay intact.

## Working with an existing collection

| Command after `python3 scripts/sync.py` | Effect |
| --- | --- |
| `status` | Compares both sides with the last shared text. This is the default. |
| `backup` | Saves a timestamped JSON snapshot of the selected card records, including available reviews, in `.mochi/backups/`. |
| `pull` | Imports new Mochi cards and edits made only in Mochi. Local edits stay pending. |
| `push` | Sends local additions and changes to Mochi and reads the saved text back. It does not push to GitHub. |

Sync is manual. Run `status` before and after each change. Make a backup before large edits. A snapshot covers the registered card records. For a full account backup, use Mochi’s own export as well.

Before sending any cards, `push` checks every deck that would receive new or edited cards. It stops the whole batch if any destination is published, public, archived, trashed or uses a template. An unchanged published deck can stay linked.

## Resolving differences

The private map ties stable filenames to Mochi IDs and the previous text. Keep the filenames when you revise a title. If the same card changes differently on both sides, sync stops. Compare the two versions and put the agreed wording on both sides, then run `pull` to record the agreement. If a file or card disappears, restore it or investigate the mapping. The scripts never propagate deletions.

An interrupted write can leave part of a batch complete. Check `status` again. Identical additions on both sides can be matched without creating another card. Avoid editing Mochi during a batch.

These scripts handle plain Markdown text and source links. They do not synchronise attachments, templates, tags or scheduling. Keep `.mochi/`, exports, authentication details and private material outside Git. Review imported content before any public commit.
