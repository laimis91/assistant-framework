"""Shared plugin manifest writer for the marketplace plugin and eval plugins.

Claude Code reads `.claude-plugin/plugin.json`; Codex reads
`.codex-plugin/plugin.json`. Both carry the same name, version and description.
The plugin must not have a root `plugin.json`: Codex prefers one in the Agent
Plugins format, and for such a plugin it inserts only the first 8,000 bytes of a
skill named with `$` (D-MP-14 in docs/specs/plugin-marketplace-packaging.md).
"""
import json
from pathlib import Path

CLAUDE_MANIFEST = Path(".claude-plugin") / "plugin.json"
CODEX_MANIFEST = Path(".codex-plugin") / "plugin.json"
ROOT_MANIFEST = Path("plugin.json")


def manifest_payloads(name, version, description=None, extra=None):
    """Return {relative path: dict} for every manifest a plugin root carries."""
    payload = {"name": name, "version": version}
    if description:
        payload["description"] = description
    if extra:
        payload.update(extra)
    return {CLAUDE_MANIFEST: dict(payload), CODEX_MANIFEST: dict(payload)}


def render(payload):
    return json.dumps(payload, indent=2) + "\n"


def write_manifests(plugin_root, name, version, description=None, extra=None, claude_only=False):
    """Write the plugin manifests under plugin_root and return the written paths."""
    root = Path(plugin_root)
    written = []
    for relative, payload in manifest_payloads(name, version, description, extra).items():
        if claude_only and relative != CLAUDE_MANIFEST:
            continue
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(payload), encoding="utf-8")
        written.append(target)
    return written
