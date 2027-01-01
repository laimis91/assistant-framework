# Operating guidance: where the rules are now

This file holds no rules of its own. It stays because older setup texts and older
copies of the agent files name it.

- The rules for every step stand under "Always" near the top of this skill's
  `SKILL.md`. They hold for every run that loaded the skill, and for every worker
  that such a run started: a worker reads them there, and `repeated-work.md` in this
  folder when it exists, and returns its decisions to its lead.
- When your setup says that nobody is watching the session or will answer in it,
  follow [unattended runs](unattended-runs.md).
- How to ask for a decision, what counts as approval and where a question goes:
  [decision stops](decision-stops.md).
- Skills that repeat work or answer a request with several parts also have
  `repeated-work.md` and `request-alignment.md` in this folder and say when to open
  them.
