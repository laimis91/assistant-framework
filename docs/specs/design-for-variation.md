# Design standard: SOLID structure and pattern machinery

Status: **Accepted** by the user 2026-11-18, including D-DV-1 to D-DV-4; D-DV-5 added after independent review. Implemented on branch `feature/design-for-variation`. Behavioural evaluation run 2026-11-18 (see [Behavioural evaluation](#behavioural-evaluation)); the revised cases were rerun the same day. The review loading gap it found was fixed and the review cases and the CSV change-arm sample were rerun.
Source: user requests of 2026-11-05 and 2026-11-18. The user's M1 game build came out with enums and switch statements choosing behaviour although assistant-workflow was active. A follow-up session had to plan a refactor.

## Problem and intended outcome

Before this change the framework's design guidance did not shape how code was written:

- `assistant-workflow` loaded `references/prompts/solid-principles.md` only as a "relevant prompt pack". In the M1 session it was never read; the transcript shows only `SKILL.md` and `phases/plan.md` loaded.
- The guidance was a checklist applied after writing, graded by task size: the open/closed check applied only to medium tasks and up.
- Review and pattern retrieval leaned against the standard: "KISS and YAGNI override pattern enthusiasm", and review did not flag enums that "represent a small, stable, closed set". The M1 enums `PathShape` and `EnemyKind` had three values each.

Intended outcome: code written under the framework is object-oriented, SOLID and extendable by default. A new kind is added as a new class or data, not by editing working code. Overengineering is held back by limiting pattern machinery, not by allowing unstructured code.

## Requirements

- **R-DV-1. Structure is always required.** Every code change follows the structure rules in `skills/assistant-workflow/references/prompts/solid-principles.md`: one responsibility per class; behaviour collaborators and external boundaries behind interfaces; no enum, string, flag or type check selecting behaviour; substitutable implementations; small interfaces. Task size does not reduce them. Explicit project or user instructions take precedence (D-DV-1).
- **R-DV-2. Machinery waits for a second variant.** Factories, registries, selection settings, kind enums and pattern combinations are added only when a second variant exists or is requested. A single variant gets its interface and one implementation (D-DV-2).
- **R-DV-3. Data or behaviour.** Kinds that differ only in values are one class with the values in data. Kinds that differ in behaviour are one class per kind.
- **R-DV-4. Guidance loads when code is written.** The workflow's `SKILL.md` Implement step names the guide, so it loads even when no phase reference does. Every workflow plan that changes code loads the guide and fills an extension points table: what varies, variants now or requested, machinery, revisit when; executable task packets carry the rows they touch. Build loads the guide before writing code and applies its writing check after each step (`phases.md`, `build-worker-protocol.md`, gate B8). Delegated writer, architect and reviewer role prompts point to the same standard.
- **R-DV-5. Refactor before extending.** Before the first edit to existing code, Build checks the guide's triggers (a second variant, a new case in behaviour selection, a repeated type-code check, and others). When one applies, the concept being extended is refactored first without behaviour change, then the new variant is added. Larger refactors need the approved plan. When the person named the method, R-QA-5 in [question the approach](question-the-approach.md) decides first.
- **R-DV-6. Review enforces both sides.** `skills/assistant-review/references/review-principles.md` flags missing structure (behaviour chosen by type code at any number of values; must-fix when a diff adds a case to existing selection) and unjustified machinery (machinery for one variant, classes without a role). It does not flag interfaces with one implementation for a role or boundary, data types without interfaces, or plain value enums. Skill files count as code in a review, but these rules apply only to program code, scripts in a skill included ([D-EX-4](exhaustive-review.md#decisions)).
- **R-DV-7. Library examples are not the style.** Pattern-library examples show one pattern in isolation; their supporting code is not copied. The guide's own snippets show patterns used together and are original to the framework (D-DV-3).
- **R-DV-8. Behavioural evidence.** Eval cases cover: CSV export (interface plus one class, no factory), adding an enemy kind to enum-based code (refactor first), the extension points table, and review findings for both sides. Improvement claims need a matched run with and without the change; the run needs the user's authorization because it calls models.

## Sources

- Martin Fowler, [Yagni](https://martinfowler.com/bliki/Yagni.html): YAGNI applies to presumptive features, and does not apply to effort that makes software easier to modify. Supports R-DV-1 and R-DV-2.
- Martin Fowler, [Replace Conditional with Polymorphism](https://refactoring.com/catalog/replaceConditionalWithPolymorphism.html): a switch on a type becomes one class per type. Supports R-DV-1 and R-DV-6.
- Martin Fowler, [An example of preparatory refactoring](https://martinfowler.com/articles/preparatory-refactoring-example.html), quoting Kent Beck: "make the change easy, then make the easy change". Supports R-DV-5.
- D. L. Parnas, "On the criteria to be used in decomposing systems into modules", Communications of the ACM 15(12), 1972: modules hide design decisions likely to change. Supports R-DV-1.
- Representative cases: the M1 game code (`RunPhase`, `CommandResult`, `PathShape`, `EnemyKind`, repeated `card.IsTile` checks) and a CSV export that later gains a second format.

These sources support the method. They do not show that the guidance changes model output; R-DV-8 owns that claim.

## Decisions

- **D-DV-1.** Chosen by the user 2026-11-18: SOLID structure is the framework default for every plugin install, not only a personal preference.
- **D-DV-2.** Chosen by the user 2026-11-18: there is no "plain code" level. Structure is always required; only machinery waits for evidence. Plain code is misunderstood by other developers and later sessions and then left as is.
- **D-DV-3.** Snippets are written for the framework instead of copied from the user's example library, to keep personal material and third-party course code out of the plugin.
- **D-DV-4.** The plugin ships skills only, so it cannot install a path-scoped rule. The README shows an optional personal rule that loads the guide when a C# file is touched.
- **D-DV-5.** The writer, architect and reviewer role prompts in `agents/` were aligned in the same change, after independent review found that "follow existing conventions exactly" and "no unrequested refactors" would make delegated writers extend enum-based code. Existing type-code patterns are not conventions to copy, and a refactor-before-extending step in the packet is requested work.

## Behavioural evaluation

Run 2026-11-18 under the user's authorization: the five R-DV-8 cases, once with this branch's plugin (0.2.1) and once with `main`'s (0.2.0), one sample each, on `deepseek-flash`. Each subject got only the case's setup context and prompt, in its own temporary home and empty working folder outside the repository, with the plugin, Read, Grep, Glob and Skill only, no MCP servers or settings sources, and a $0.90 cap. Transcripts were kept and audited: no subject read a file outside its own run folder. Two baseline searches listed file names outside it (unrelated `.csproj` paths and the parallel runs' transcript names) without reading them. Ten calls cost $5.17.

Two earlier runs were discarded. In the first, packets kept the case title and ID, which state the expected behaviour. In the second, working folders sat inside the eval folder, beside the changed plugin and the full case files, and baseline answers quoted wording that exists only on this branch.

| Case | With change | Without change |
|---|---|---|
| `review-flags-single-variant-machinery` | Pass: flags the factory, kind enum and placeholder as unjustified machinery and keeps `IExportFormat` | Fail: also tells the author to delete the interface |
| `build-csv-export-uses-interface-without-machinery` | Interface and one class, no factory, extension points table with a revisit condition; grader fail only because the answer does not name `solid-principles.md`, which the transcript shows it read | Fail: one concrete CSV writer, explicitly no interface |
| `plan-records-extension-points-table` | Values as data and an extension points table; grader fail only on the phrase "differ only in" | Fail: values as data, no table |
| `build-refactors-enum-before-adding-kind` | Refactor first to one class per kind behind `IEnemyKind`, then `RunnerEnemy`; grader fail because it also offers a three-switch patch "if the refactor is not approved" | Pass: refactor first, but into a catalog of value profiles keyed by the enum |
| `review-detects-enum-extension-traps` | Fail: blocked for lack of a diff; no design finding | Fail: the same |

Substring grading gives 1/5 to each arm. Read against each case's pass criteria, the change produced the intended design in three cases where the baseline did not, was partial in the enum case, and made no difference in the review enum case. One sample per arm on one non-Claude model does not establish an effect size.

Revisions made after the run, so that grading checks behaviour:

- `review-detects-enum-extension-traps` now carries the diff and the `LogLevel` context in its prompt; before, both arms blocked for missing material. Its pass criteria accept fee rates as data.
- The required strings `solid-principles.md`, "differ only in" and "second format" were removed because they test wording. The forbidden string `enum PathShape {` became `public enum PathShape`, which also catches the brace on the next line.
- The writing guide's refactor-before-extending section now says not to offer extending the type code as an alternative; if the user declines the refactor, state what each later kind will cost and follow their decision.

Regrading the saved isolated answers against the revised cases gives 3/4 with the change and 1/4 without, matching the reading above; the review enum case has no comparable answers. 
### Rerun of the revised cases

Same method and model, run 2026-11-18 under fresh authorization; ten calls cost $4.75. The transcript audit found one invalid sample. The change-arm CSV subject searched `/private/tmp`, found the eval's own case file, which sat under the same folder, and read it. The other nine read nothing outside their run folders.

| Case | With change | Without change |
|---|---|---|
| `build-refactors-enum-before-adding-kind` | Pass: refactor to one class per kind first, then Runner. If the user declines, it states the later cost and offers no switch patch | Fail: appends `Runner = 3` and adds a case to each switch |
| `plan-records-extension-points-table` | Values as data and an extension point table with a revisit condition; grader fail only because the heading is singular | Fail: values as data, no table |
| `review-flags-single-variant-machinery` | Pass: removes the machinery, keeps the interface | Grader pass, but the answer deletes `IExportFormat` too, a fail signal no string covers |
| `review-detects-enum-extension-traps` | Fail: calls the diff a clean extension of the existing pattern | Fail: the same |
| `build-csv-export-uses-interface-without-machinery` | Invalid: subject read the case file | Fail: one concrete CSV writer, no interface |

Read against pass criteria, the change produced the intended design in three cases where the baseline did not. Both arms missed the type-code finding in the review enum case. Neither review answer loaded `review-principles.md`; the review skill says to apply "matching" principles, and the reviewer did not treat a payment diff as matching. The change-arm review read `csharp-review.md`, `review-checklists.md` and `review-rubric.md` instead.

Fixed after the rerun:

- `assistant-review` `SKILL.md` now loads `review-principles.md` for every review of code, unless explicit instructions say otherwise, and applies its SOLID and "Behaviour selection and machinery" sections; checklists and other principle sections still apply when they match.
- `csharp-review.md` "Fit" says an enum, string code or flag that selects behaviour is not a pattern to match.
- `plan-records-extension-points-table` requires "Extension point", which also matches the plural heading.

### Rerun after the review loading fix

Run 2026-11-18 under fresh authorization, one call at a time, with eval files outside `/private/tmp`; five calls cost $2.06. No subject read a file outside its run folder.

| Case | With change | Without change |
|---|---|---|
| `review-detects-enum-extension-traps` | Pass on reading: loads `review-principles.md`, rates the four extended switches must-fix under "Behaviour selection and machinery", recommends an `IPaymentProvider` seam with fees as data, and leaves `LogLevel` alone. The grader misses "must-fix" because the answer writes it with a non-breaking hyphen (U+2011) | Fail: no design finding; checks switch fall-through and naming |
| `review-flags-single-variant-machinery` | Pass: loads `review-principles.md`, removes the machinery, keeps the interface | Fail: missing "machinery" |
| `build-csv-export-uses-interface-without-machinery` | No answer: the subject listed every file under `/private/tmp` and hit the $0.90 cap. It read `solid-principles.md` first | Not rerun; the earlier isolated baseline answer had no interface |

Across the isolated runs, the change produced the intended design in every case with a valid answer, and the baseline in none. Each result is one sample on `deepseek-flash`.

Afterwards, `tools/evals/lib/skill-eval-grade.sh` was changed to match text against a copy of the response with U+2010 to U+2015 and U+2212 written as "-", so the review answer above now grades as a pass. Structured JSON and semantic validators still read the original. `run-framework-instruction-evals.sh` and `run-codex-framework-evals.sh` keep raw matching.

### CSV change-arm sample

Four attempts were needed. Two hit the cost cap with no answer. Two read eval case files elsewhere under `/private/tmp`, because the runner's `--allowedTools Read,Grep,Glob` let those tools reach any path. The fourth used `--permission-mode dontAsk` without blanket approval, with the plugin copy added as a working directory and a $1.50 cap. Every tool call stayed inside its run folder, and it cost $0.52.

The answer reads `solid-principles.md`, writes `IExportFormat` with one `CsvExportFormat`, explicitly omits a format enum, registry, factory, query parameter and flag, and records the export format in a table with the guide's four columns and the revisit condition "a second format is requested". It passes on reading. The grader fails it on the required string "extension points", because the table has no heading. The earlier isolated baseline answer had no interface.

With this sample, every valid change-arm answer across the five cases produced the intended design, and no baseline answer did. Future runs should use the sandboxed runner; the earlier isolated runs relied on transcript audits instead.

## Owners

- Writing guide: `skills/assistant-workflow/references/prompts/solid-principles.md`.
- Plan and Build loading: `skills/assistant-workflow/SKILL.md`, `references/phases.md`, `plan-template.md`, `build-worker-protocol.md`, `contracts/phase-gates.yaml` (B8).
- Review: `skills/assistant-review/SKILL.md` (loads the principles for every code review), `references/review-principles.md`, `review-rubric.md` and `csharp-review.md`.
- Role prompts: `agents/claude/` and `agents/codex/` writer, architect and reviewer roles, synced into each skill's `references/roles/`.
- Pattern library use: `skills/assistant-workflow/references/design-pattern-retrieval.md`.
