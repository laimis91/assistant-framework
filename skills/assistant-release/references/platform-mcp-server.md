# MCP server release

Sources retrieved 2026-12-11: Model Context Protocol specification
2026-07-28, *Versioning and Compatibility*
(https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning).
Recheck a deciding fact against the source when it is older than the
release; the protocol changes between revisions.

## Find

- How the server reaches users: a package run locally over stdio (npm, PyPI,
  NuGet, a container image), or a remote server over Streamable HTTP.
- Which protocol revisions the server supports, and which clients the users
  run.
- Tool names, input schemas and result shapes that changed since the live
  version.

## Stages

- Package-distributed servers follow the package reference (npm or NuGet):
  pre-release version or dist-tag first.
- Remote servers follow the web service reference: canary or slot, then all.

## Way back

- Remote: redeploy the previous version.
- Package: publish a fixed higher version; clients that pin a version stay on
  it until their configuration changes.

## Traps

- Renaming or removing a tool, or tightening its input schema: agents and
  saved prompts that call it break silently. Add the new tool or field, keep
  the old one working, and remove it in a later release.
- Protocol revision changes: since 2026-07-28 every request carries its
  protocol version and a server answers an unsupported one with
  `UnsupportedProtocolVersionError`; older clients use the `initialize`
  handshake. A server that drops the older era breaks those clients, which
  have no way to move forward on their own. Support both eras until users have
  moved.
- Changing what a tool does without changing its name, so a client's approval
  of that tool now covers a different action.

## Watch

Error responses per tool, unsupported-version errors, and user reports from
the clients they use. A locally run server usually has no telemetry; say so.
