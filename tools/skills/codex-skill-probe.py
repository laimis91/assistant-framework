#!/usr/bin/env python3
"""Check that Codex inserts every long SKILL.md whole when it is named with `$`.

Usage: codex-skill-probe.py <codex binary> [checkout] [--upgrade-from <older checkout>]

Run it by hand on a new Codex version or after a packaging change; CI has no Codex
binary. It installs the plugin from the checkout (default: this repository) into a
disposable HOME and answers Codex from a fake model server on 127.0.0.1, so it calls
no model, needs no login and leaves ~/.codex alone. It names each skill over 8,000
bytes once. With --upgrade-from it installs the older checkout first and then upgrades.
Exit codes: 0 every long skill arrived whole, 1 at least one was cut, 2 could not measure.
See D-MP-14 in docs/specs/plugin-marketplace-packaging.md.
"""
import argparse
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback
from pathlib import Path

CODEX_LIMIT = 8000  # MAX_SKILL_PROMPT_BYTES in openai/codex codex-rs/ext/skills/src/render.rs
MARKETPLACE_PARTS = (".agents", ".claude-plugin", "plugins")
MARKETPLACE_FILE = ".agents/plugins/marketplace.json"
# Codex accepts no file:// marketplace, so git rewrites this unreachable URL to a local folder.
MARKETPLACE_URL = "https://localhost.invalid/marketplace.git"
TRUNCATION_WARNING = "exceeded the main prompt context limit"
COMMAND_TIMEOUT_SECONDS = 120


def stop(reason):
    """End the probe without a verdict."""
    print(reason, file=sys.stderr)
    sys.exit(2)


class FakeModel(http.server.BaseHTTPRequestHandler):
    """Answer every request with "ok" and keep what Codex sent."""

    requests = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.requests.append(json.loads(self.rfile.read(length)))
        message = {"type": "message", "role": "assistant", "id": "m", "content": [{"type": "output_text", "text": "ok"}]}
        usage = {
            "input_tokens": 0,
            "input_tokens_details": None,
            "output_tokens": 0,
            "output_tokens_details": None,
            "total_tokens": 0,
        }
        events = [
            {"type": "response.created", "response": {"id": "r"}},
            {"type": "response.output_item.done", "item": message},
            {"type": "response.completed", "response": {"id": "r", "usage": usage}},
        ]
        body = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Probe:
    """A disposable Codex installation that reads the plugin from a local git marketplace."""

    def __init__(self, codex, root, port):
        self.codex = codex
        self.market = root / "marketplace"
        self.work = root / "work"
        home = root / "home"
        codex_home = home / ".codex"
        for folder in (self.market, self.work, codex_home):
            folder.mkdir(parents=True)
        (codex_home / "config.toml").write_text(
            'model = "fake"\nmodel_provider = "fake"\ncheck_for_update_on_startup = false\n'
            "[analytics]\nenabled = false\n"
            f'[model_providers.fake]\nname = "fake"\nbase_url = "http://127.0.0.1:{port}/v1"\n'
            'wire_api = "responses"\nrequest_max_retries = 0\nstream_max_retries = 0\n',
            encoding="utf-8",
        )
        (home / ".gitconfig").write_text(
            f'[url "file://{self.market}"]\n\tinsteadOf = {MARKETPLACE_URL}\n'
            "[user]\n\tname = probe\n\temail = probe@localhost.invalid\n",
            encoding="utf-8",
        )
        self.env = {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(codex_home), "TMPDIR": str(root)}
        self.run("git", "init", "-q", "-b", "main", cwd=self.market)

    def run(self, *command, cwd=None):
        try:
            done = subprocess.run(
                command,
                cwd=cwd or self.work,
                env=self.env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            stop(f"no answer in {COMMAND_TIMEOUT_SECONDS} seconds: {' '.join(command)}")
        if done.returncode:
            stop(f"failed: {' '.join(command)}\n{done.stdout}{done.stderr}")
        return done.stdout + done.stderr

    def publish(self, checkout):
        """Make the checkout's marketplace files the next commit of the local marketplace."""
        for name in MARKETPLACE_PARTS:
            shutil.rmtree(self.market / name, ignore_errors=True)
            shutil.copytree(checkout / name, self.market / name)
        self.run("git", "add", "-A", cwd=self.market)
        self.run("git", "commit", "-qm", "publish", cwd=self.market)

    def install(self, checkout):
        self.publish(checkout)
        market = json.loads((checkout / MARKETPLACE_FILE).read_text(encoding="utf-8"))
        self.run(self.codex, "plugin", "marketplace", "add", MARKETPLACE_URL)
        self.run(self.codex, "plugin", "add", f"{market['plugins'][0]['name']}@{market['name']}")

    def upgrade(self, checkout):
        self.publish(checkout)
        self.run(self.codex, "plugin", "marketplace", "upgrade")

    def inserted_bytes(self, plugin, skill, source):
        """Name the skill in a new session; return how much of source arrived and whether Codex warned."""
        FakeModel.requests.clear()
        log = self.run(
            self.codex, "exec", "--json", "--sandbox", "read-only", "--skip-git-repo-check", f"${plugin}:{skill} test"
        )
        texts = [
            part["text"]
            for request in FakeModel.requests
            for item in request["input"]
            if item.get("type") == "message"
            for part in item["content"]
            if "text" in part
        ]
        block = next((text for text in texts if text.lstrip().startswith("<skill>")), None)
        if block is None:
            stop(f"Codex inserted nothing for ${plugin}:{skill}; the probe cannot measure this version")
        if "</path>\n" not in block or "\n</skill>" not in block:
            stop(f"Codex wraps ${plugin}:{skill} in a form this probe does not know; update inserted_bytes")
        body = block.split("</path>\n", 1)[1].rsplit("\n</skill>", 1)[0].encode()
        same = 0
        while same < min(len(body), len(source)) and body[same] == source[same]:
            same += 1
        return same, TRUNCATION_WARNING in log

    def report(self, label, checkout):
        """Print one line per long skill and return how many arrived cut."""
        long_skills = [
            path for path in sorted(checkout.glob("plugins/*/skills/*/SKILL.md")) if path.stat().st_size > CODEX_LIMIT
        ]
        if not long_skills:
            stop(f"no shipped SKILL.md in {checkout} is over {CODEX_LIMIT} bytes; nothing to measure")
        cut = 0
        for path in long_skills:
            source = path.read_bytes()
            arrived, warned = self.inserted_bytes(path.parts[-4], path.parent.name, source)
            whole = arrived == len(source) and not warned
            cut += not whole
            print(
                f"{label:7} {path.parent.name:26} {arrived:6} of {len(source):6} bytes  "
                f"{'whole' if whole else 'CUT':5}  Codex warned: {'yes' if warned else 'no'}"
            )
        return cut


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("codex", help="path of the Codex binary to test")
    parser.add_argument("checkout", nargs="?", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--upgrade-from", type=Path, metavar="OLDER_CHECKOUT")
    args = parser.parse_args()
    codex = shutil.which(args.codex)
    if not codex:
        parser.error(f"no Codex binary at {args.codex}")
    for checkout in filter(None, (args.checkout, args.upgrade_from)):
        missing = [name for name in (*MARKETPLACE_PARTS, MARKETPLACE_FILE) if not (checkout / name).exists()]
        if missing:
            parser.error(f"{checkout} has no {', '.join(missing)}")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeModel)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(prefix="codex-skill-probe-") as folder:
        probe = Probe(str(Path(codex).resolve()), Path(folder).resolve(), server.server_port)
        if args.upgrade_from:
            probe.install(args.upgrade_from)
            probe.report("before", args.upgrade_from)
            probe.upgrade(args.checkout)
            cut = probe.report("after", args.checkout)
        else:
            probe.install(args.checkout)
            cut = probe.report("now", args.checkout)
        version = probe.run(probe.codex, "--version").splitlines()[0]
    print(f"{version}: {f'{cut} skills cut' if cut else 'every long skill arrived whole'}")
    return 1 if cut else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # Python would exit 1, which here means "a skill was cut"
        traceback.print_exc()
        sys.exit(2)
