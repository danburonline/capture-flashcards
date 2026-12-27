"""Talk to the authenticated Mochi MCP server through the local Codex CLI."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from contextlib import contextmanager

from validate import ROOT, DECKS, require


class Client:
    def __init__(self, process):
        self.process = process
        self.seq = 0

    def request(self, method, params, notify=False):
        self.seq += 1
        msg = {"method": method, "params": params}
        if not notify:
            msg["id"] = self.seq
        self.process.stdin.write(json.dumps(msg) + "\n")
        self.process.stdin.flush()
        if notify:
            return
        for line in self.process.stdout:
            obj = json.loads(line)
            if obj.get("id") != self.seq or "method" in obj:
                continue
            if "error" in obj:
                raise RuntimeError(f"Codex could not run {method}. Check the Mochi MCP connection.")
            return obj["result"]
        raise RuntimeError("The Codex app server stopped.")

    def start(self):
        self.request("initialize", {"clientInfo": {"name": "flashcards", "title": "Flashcards",
                     "version": "1.0"}, "capabilities": {"experimentalApi": True}})
        self.request("initialized", {}, notify=True)
        result = self.request("mcpServerStatus/list",
                              {"serverName": "mochi", "detail": "toolsAndAuthOnly"})
        require(any(x["name"] == "mochi" and "list_cards" in x["tools"] for x in result["data"]),
                "Connect the Mochi MCP server in Codex under the name mochi.")
        info = self.request("thread/start", {"ephemeral": True, "sandbox": "read-only",
                                            "cwd": str(ROOT)})
        self.thread = info["thread"]["id"]

    def call(self, tool, args):
        require(tool in {"list_decks", "get_deck", "list_cards", "get_card",
                         "create_card", "update_card"}, "Unsupported Mochi operation.")
        out = self.request("mcpServer/tool/call", {"threadId": self.thread,
                           "server": "mochi", "tool": tool, "arguments": args})
        if out.get("isError"):
            raise RuntimeError(f"Mochi rejected {tool}. Check access and run status again.")
        return out.get("structuredContent") or json.loads(out["content"][0]["text"])

    def paths(self):
        docs = self.call("list_decks", {})["docs"]
        result = {}
        for folder, spec in DECKS.items():
            parent = None
            for name in spec["path"]:
                matches = [d for d in docs if d["name"] == name and d.get("parent-id") == parent]
                require(len(matches) == 1, f"Missing or ambiguous deck: {name}")
                parent = matches[0]["id"]
            result[folder] = parent
        require(len(set(result.values())) == len(result), "Deck paths overlap.")
        return result

    def cards(self, deck):
        args = {"deck-id": deck, "limit": 100}
        result = {}
        while True:
            page = self.call("list_cards", args)
            for c in page["docs"]:
                require(c["deck-id"] == deck and c["id"] not in result, "Inconsistent Mochi page.")
                require(not c.get("trashed?") and not c.get("archived?") and not c.get("template-id"),
                        "Only active, plain Markdown cards are supported.")
                result[c["id"]] = c
            new = page.get("bookmark")
            if not new or not page["docs"]:
                return result
            require(new != args.get("bookmark"), "Repeated Mochi bookmark.")
            args["bookmark"] = new

    def write(self, deck, cid, before, after):
        if cid is None:
            saved = self.call("create_card", {"deck-id": deck, "content": after})
            cid = saved["id"]
        else:
            live = self.call("get_card", {"card-id": cid})
            require(live["deck-id"] == deck and live["content"] == before
                    and not live.get("trashed?") and not live.get("archived?"),
                    "Card changed during sync. Run status again.")
            self.call("update_card", {"card-id": cid, "content": after})
        verified = self.call("get_card", {"card-id": cid})
        require(verified["deck-id"] == deck and verified["content"] == after,
                "Could not verify saved text. Run status again.")
        return cid


@contextmanager
def connect():
    bundled = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")
    cmd = os.environ.get("CODEX_BIN") or (str(bundled) if bundled.exists() else shutil.which("codex"))
    require(cmd, "Install the Codex CLI or set CODEX_BIN.")
    child = subprocess.Popen([cmd, "app-server", "--stdio"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        client = Client(child)
        client.start()
        yield client
    finally:
        child.stdin.close()
        try:
            child.wait(4)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait()
