"""Sync selected decks by content. No delete, move, publish or Git operations."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import sys
from tempfile import NamedTemporaryFile

from mochi import connect
from validate import (ROOT, DECKS, check_collection, indexes, read_collection, read_overview,
                      require, slug, title, to_markdown)

PRIVATE = ROOT / ".mochi"
STATE = PRIVATE / "state.json"


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def save(path, text):
    require(path.resolve() == path, f"Unexpected symlink at {path.name}.")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def dump(path, obj):
    save(path, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def bind(local, remote, ids):
    """Only match identical, unambiguous content. Never guess from a title."""
    state = {}
    for deck, files in local.items():
        by_text = {text: cid for cid, text in remote[deck].items()}
        require(len(files) == len(by_text) == len(remote[deck])
                and set(files.values()) == set(by_text), f"Not an exact match: {deck}")
        pairs = {name: {"id": by_text[text], "base": digest(text)} for name, text in files.items()}
        state[deck] = {"deck": ids[deck], "cards": pairs}
    return state


def classify(local, remote, base):
    if local is None or remote is None:
        return "missing"
    if local == remote:
        return "same" if digest(local) == base else "agree"
    if digest(local) == base:
        return "pull"
    if digest(remote) == base:
        return "push"
    return "conflict"


def plan(local, remote, ids, state):
    require(set(state) == set(local) == set(remote) == set(ids), "Deck list changed. Check the mapping.")
    steps = []
    for deck, files in local.items():
        require(ids[deck] == state[deck]["deck"], f"Deck identity changed: {deck}")
        known = state[deck]["cards"]
        mapped = {entry["id"] for entry in known.values()}
        require(len(mapped) == len(known), "Repeated Mochi ID in local state.")
        live = remote[deck]
        for name, entry in known.items():
            cid = entry["id"]
            what = classify(files.get(name), live.get(cid), entry["base"])
            if what != "same":
                steps.append((what, deck, name, cid))
        added = set(files) - set(known)
        incoming = set(live) - mapped
        if incoming and added:
            # A write may have succeeded just before the connection was lost.
            for name in sorted(added):
                matches = [cid for cid in incoming if live[cid] == files[name]]
                if len(matches) == 1:
                    steps.append(("agree", deck, name, matches[0]))
                    incoming.remove(matches[0])
                    added.remove(name)
            require(not incoming or not added, f"New cards on both sides of {deck}. Reconcile first.")
        for name in sorted(added):
            steps.append(("create", deck, name, None))
        next_num = max(int(n.split("-")[0]) for n in files) + 1
        for cid in sorted(incoming):
            suffix = slug(title(live[cid])) if DECKS[deck]["mode"] == "theory" else "case"
            name = f"{next_num:03}-{suffix}.md"
            steps.append(("import", deck, name, cid))
            next_num += 1
    return steps


def check_destinations(client, ids, steps):
    """Check every destination before the first remote write."""
    destinations = {deck for what, deck, _, _ in steps if what in {"push", "create"}}
    for deck in sorted(destinations):
        info = client.call("get_deck", {"deck-id": ids[deck]})
        require(not any(info.get(x) for x in ("published?", "public?", "trashed?",
                "archived?", "template-id", "publish-id")), f"Unexpected Mochi deck settings: {deck}")


def run(action, client):
    ids = client.paths()
    records = {key: client.cards(did) for key, did in ids.items()}
    remote = {k: {cid: v["content"] for cid, v in cards.items()} for k, cards in records.items()}
    if action == "backup":
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        dump(PRIVATE / "backups" / (stamp + ".json"), records)
        print("Saved a private snapshot of the selected Mochi card records, including available reviews.")
        return
    local = read_collection()
    if action == "bind":
        existing = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
        require(set(existing) <= set(local), "A previously linked deck is missing.")
        new = {deck: files for deck, files in local.items() if deck not in existing}
        require(new, "Already linked. Use status.")
        for deck, data in existing.items():
            require(ids[deck] == data["deck"], f"Deck identity changed: {deck}")
        for deck, files in new.items():
            if remote[deck]:
                existing.update(bind({deck: files}, remote, ids))
            else:
                existing[deck] = {"deck": ids[deck], "cards": {}}
        dump(STATE, existing)
        print(f"Linked {len(new)} decks. No remote changes. Review status before pushing.")
        return
    require(STATE.exists(), "Run bind once on matching decks.")
    state = json.loads(STATE.read_text(encoding="utf-8"))
    steps = plan(local, remote, ids, state)
    for what, deck, name, cid in steps:
        print(f"{what:9} {deck}/{name}")
    if not steps:
        print(f"In sync: {sum(map(len, local.values()))} cards in {len(ids)} decks.")
        return
    counts = Counter(step[0] for step in steps)
    require(not counts["missing"] and not counts["conflict"],
            "Missing or independently edited cards. Reconcile by hand. No changes made.")
    if action == "status":
        return
    pull = action == "pull"
    require(pull or action == "push", "Unknown command.")
    require(pull or not (counts["pull"] or counts["import"]), "Pull remote changes first.")
    target = deepcopy(local)
    for what, deck, name, cid in steps:
        if what in {"pull", "import"}:
            target[deck][name] = remote[deck][cid]
    check_collection(target)
    read_overview()  # Check the deck markers before writing cards or updating the private map.
    if not pull:
        check_destinations(client, ids, steps)
    for what, deck, name, cid in steps:
        file = ROOT / "decks" / deck / name
        if what in {"push", "create"} and pull:
            continue
        if what == "import":
            require(not file.exists(), "A new local file appeared. Run status.")
        else:
            require(file.read_text(encoding="utf-8") == to_markdown(local[deck][name]),
                    "Local card changed during sync. Run status.")
        content = target[deck][name]
        if what in {"pull", "import"}:
            save(file, to_markdown(content))
        elif what in {"push", "create"}:
            cid = client.write(ids[deck], cid, remote[deck].get(cid), content)
        state[deck]["cards"][name] = {"id": cid, "base": digest(content)}
        dump(STATE, state)
    indexes(read_collection(), write=True)
    print("Finished. Run status to compare both sides.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="status",
                        choices=["status", "bind", "pull", "push", "backup"])
    args = parser.parse_args()
    os.umask(0o077)
    try:
        require(not PRIVATE.is_symlink() and not STATE.is_symlink(), "Unexpected local symlink.")
        with connect() as connection:
            run(args.action, connection)
    except (OSError, KeyError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
