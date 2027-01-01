# Skill Design Checklist

Use the [design guide](skill-contract-design-guide.md) for the changed boundary.
This is a set of prompts, not a requirement to add files or fields. A plain skill
(a `SKILL.md` with no `contracts/`, `evals/` or index) is reviewed from that file
alone: skip questions about absent files, report them as not applicable, and do
not flag a missing contract or eval as a defect. A file the `SKILL.md` itself
tells the agent to load is a referenced dependency: report it missing.

- Does the skill solve the requested job with concise, actionable instructions?
- Are its name, description, metadata, dependencies, and invocation policy valid
  and preserved unless explicitly changed?
- For a new skill, does the name say when to use it? Codex shows the model only
  the name by default. Existing names are preserved, as above.
- Are material questions resolved from context or safe defaults before asking?
- Does each added contract or controller have a named consumer and a concrete
  failure it prevents? Can existing instructions or a producer format suffice?
- Do supplied contracts have valid headers, types, explicit enums, conditional
  requiredness, and actionable recovery? Do handoff fields match their consumer?
- Do referenced files and any declared index resolve without escaping the root?
- Do public/domain interfaces preserve semantic meaning, with explicit primitive
  boundary exceptions, conversions, validation, and compatibility when needed?
- Are approvals, permissions, read-only operations, bounded recovery, and actual
  workflow safety requirements intact?
- In a `SKILL.md` over 8,000 bytes, do the main approval, safety, privacy and
  reference-loading rules (for this framework's skills, those its R-MP-26 check
  lists) come before byte 8,000, frontmatter included? Does a line under the
  title name the last line the file ends with and say to read the rest when it
  is missing? Length alone is not a defect.
- Does every rule the skill needs ship in the skill or its shared files, so
  that it works for a user with no global instructions? Does the change ask
  anyone to edit an instruction file, or make one the only place of a rule that
  a skill needs?
- Does a rule that must hold at every step stand in `SKILL.md` itself, and does the
  text say when to open each file for a step? A file read "once at the start" is
  gone after a compaction.
- Is persisted/shared state bound to current source identity, with pre-build and
  completion evidence where required? Are missing loaded runtimes still blockers?
- Are actual checks, evidence gaps, and exclusions reported without treating
  structural validity or phrase matches as proof of activation or improvement?
- Do activation examples include two distinct positives and a nearby negative,
  and does the description trigger on the right requests without contradicting
  the body? Is each instruction testable by an eval?
- Does the skill duplicate an authority another skill owns, or name judgment
  guidance whose cue-to-method decisions lack an evidenced source?
- Which checks did the validator not run (handoff fields, nested or conditional
  `on_missing`), so a reviewer must check them by hand?

For existing consumed schemas, preserve the producer format and update affected
consumers together. Breaking required-field changes need versioning and a
migration note. Human-only summaries need no canonical verification envelope;
carry canonical verification results unchanged when a consumer requires them.
