"""Validate the public Markdown collection and build the deck indexes."""
import argparse
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DECKS = json.loads((ROOT / "decks.json").read_text(encoding="utf-8"))
DIVIDER = "\n---\n"
REVEAL = "\n\n<details>\n<summary>Reveal the answer</summary>\n\n"
END = "\n\n</details>\n"
LINK = re.compile(r"\[([^\]\n]+)\]\((https://[^)\s]+)\)")
NUMBERED = re.compile(r"(\d{3,})-[a-z0-9]+(?:-[a-z0-9]+)*\.md")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def deck_path(key):
    require(re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+", key),
            "Deck keys must have three relative, lower-case path components.")
    folder = ROOT / "decks" / key
    require(folder.resolve() == folder and folder.is_dir(), f"Bad deck path: {key}")
    return folder


def normal(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def title(content):
    titles = re.findall(r"^## (.+)$", content, re.MULTILINE)
    require(len(titles) == 1, "Use one level-two heading per card.")
    return titles[0]


def slug(text):
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")[:90].strip("-") or "card"


def to_markdown(content):
    require(content.count(DIVIDER) == 1, "Expected one Mochi side separator.")
    front, back = content.split(DIVIDER)
    return front + REVEAL + back + END


def from_markdown(text):
    require(text.count(REVEAL) == 1 and text.endswith(END), "Invalid answer disclosure.")
    return text[:-len(END)].replace(REVEAL, DIVIDER)


def check_card(content, mode):
    require(content.count(DIVIDER) == 1, "Expected one question and one answer.")
    front, back = content.split(DIVIDER)
    require(front.strip() and back.strip() and "?" in front, "Missing question or answer.")
    require(title(content).strip(), "Empty heading.")
    require((front.startswith("## ") if mode == "theory" else back.startswith("## ")),
            "Put the heading on the expected side.")
    require(not re.search(r"</?[a-zA-Z]|!\[|\[\[", content), "Embedded markup or attachment.")
    links = LINK.findall(back)
    require(links and len(links) == content.count("]("), "Use labelled HTTPS sources on the back.")
    for label, url in links:
        parsed = urlsplit(url)
        require(label.strip() and parsed.hostname and parsed.username is None
                and url.count("#") <= 1 and parsed.hostname not in {"localhost", "127.0.0.1"},
                "Malformed or private source URL.")
    return len(links)


def check_collection(cards):
    fronts = {}
    total_links = 0
    for deck, spec in DECKS.items():
        require(cards.get(deck), f"Empty deck: {deck}")
        require(spec["mode"] in {"theory", "case"}, "Unknown deck mode.")
        seen = set()
        for filename, content in cards[deck].items():
            try:
                number = NUMBERED.fullmatch(filename)
                require(number and int(number[1]) > 0, "Use a numbered Markdown filename.")
                n = int(number[1])
                require(n not in seen, "Duplicate card number.")
                seen.add(n)
                total_links += check_card(content, spec["mode"])
                front = normal(content.partition(DIVIDER)[0])
                require(front not in fronts, f"Duplicate question with {fronts.get(front)}.")
                fronts[front] = filename
            except ValueError as error:
                raise ValueError(f"{deck}/{filename}: {error}") from error
    return len(fronts), total_links


def read_collection():
    cards = {}
    for deck in DECKS:
        folder = deck_path(deck)
        cards[deck] = {}
        for file in sorted(folder.glob("*.md")):
            if file.name == "README.md":
                continue
            require(not file.is_symlink(), f"Unexpected symlink: {file.name}")
            try:
                cards[deck][file.name] = from_markdown(file.read_text(encoding="utf-8"))
            except ValueError as error:
                raise ValueError(f"{file.name}: {error}") from error
    for file in (ROOT / "decks").rglob("*.md"):
        require(file.parent.relative_to(ROOT / "decks").as_posix() in DECKS,
                f"Unregistered deck: {file.parent}")
    check_collection(cards)
    return cards


def indexes(cards, write=False):
    for deck, spec in DECKS.items():
        section = spec.get("sections", {})
        heading = spec["path"][-1]
        lines = [f"# {heading}", "", "[Flashcards](../../../../README.md)  /  " +
                 "  /  ".join(spec["path"][:-1]), "", spec["summary"], "",
                 f"{len(cards[deck])} cards. Open a prompt and choose **Reveal the answer**.", ""]
        for name in sorted(cards[deck], key=lambda s: int(s.split("-")[0])):
            content = cards[deck][name]
            num = int(name.split("-")[0])
            if str(num) in section:
                lines.extend(([""] if lines[-1] else []) + ["## " + section[str(num)], ""])
            if spec["mode"] == "theory":
                question = title(content)
            else:
                question = " ".join(content.partition(DIVIDER)[0].split("\n\n")[:-1])
                if not question:
                    question = content.partition(DIVIDER)[0]
                if len(question) > 135:
                    question = question[:132].rsplit(" ", 1)[0].rstrip(".,") + "…"
            question = html.escape(question.replace("*", "").replace("\n", " "), quote=False)
            lines.append(f"- {num:03} · [{question}]({name})")
        expected = "\n".join(lines).rstrip() + "\n"
        index = deck_path(deck) / "README.md"
        require(not index.is_symlink(), "Refusing to follow a symlink.")
        if write:
            index.write_text(expected, encoding="utf-8")
        else:
            require(index.exists() and index.read_text(encoding="utf-8") == expected,
                    f"Refresh {deck} with python3 scripts/validate.py --index")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", action="store_true", help="refresh the Markdown deck indexes")
    try:
        data = read_collection()
        indexes(data, parser.parse_args().index)
        total, citations = check_collection(data)
        print(f"Validated {len(data)} decks, {total} cards and {citations} citation links.")
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
