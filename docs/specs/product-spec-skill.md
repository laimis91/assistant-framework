# Product spec skill (assistant-product-spec)

Status: **Proposed** 2026-12-11, first version implemented in PR #136; the user decided D-PS-1 to D-PS-5 on 2026-12-11. Baseline: bacc0c1 (#134).

## Decision summary

- **Decisions**:

  | ID | Decision | Options | Recommendation or outcome |
  |---|---|---|---|
  | D-PS-1 | Skill name | `assistant-product-spec`; `assistant-spec`; `assistant-requirements` | Decided 2026-12-11 by the user on PR #136: `assistant-product-spec`. |
  | D-PS-2 | Scope beyond software | Software only; software plus physical products, 3D objects and hardware | Decided 2026-12-11 by the user: both, as recommended. |
  | D-PS-3 | Handoff when there is no repository or the product is not software | Force a Workflow handoff; hand the spec back with a fitting next step | Decided 2026-12-11 by the user: hand back with a next step (technical plan, prototype, supplier quote). Some projects are small and short-lived, built in a couple of sessions and dropped after brief use, so a forced Workflow handoff would add ceremony with no return. |
  | D-PS-4 | Activation cases | Keep the four held-out and two development cases added here and refreeze; rewrite them | Decided 2026-12-11 by the user: the cases are approved under R-EVAL-3 and the recommendation applies (refreeze with `suite.py freeze --refreeze`). Refrozen the same day. |
  | D-PS-5 | Workflow pointer | Leave Workflow unchanged; add one line in Workflow step 1 pointing a spec-less product idea to this skill | Decided 2026-12-11 by the user: add the line. Workflow step 1 now names this skill, and `routing.json` lists it among Workflow's body directions. |

- **How sure**: the method rests on published practice (sources below), not on a measured behaviour gain. No behaviour eval or live activation trial has run. Description routing against `assistant-clarify`, `assistant-thinking` and Workflow preparation is untested.

## Problem and intended outcome

The framework covers the code-change loop well but has no skill that takes a person from an idea to agreed product requirements (framework-state map, 2026-12-09). `assistant-clarify` separates tangled intents but produces no spec. Workflow's Requirement Acceptance Map (`skills/assistant-workflow/references/requirement-acceptance-map.md`) needs requirements with binary acceptance criteria, but assumes someone already knows them. A non-expert has neither the vocabulary nor the checklist to get there.

The intended result is an instruction-only skill that interviews a non-expert in plain language, judges whether the idea is the right thing to build, and writes a reviewable spec: users, problem, success measures, numbered requirements with pass/fail acceptance criteria, out of scope and open decisions, with every guess marked. An approved spec maps onto Workflow's acceptance map without authorizing implementation.

## Requirements

### Method

- **R-PS-1. Problem before solution.** Before writing requirements the skill establishes who the product is for, the problem and today's workaround, why now, how success is measured, the appetite and the constraints. An unknown problem or success measure is the main open question, not a confident guess.
- **R-PS-2. Suitability.** The skill checks value, usability, feasibility and viability risks, routes execution-only unknowns to `assistant-spike` and source questions to `assistant-research`, and proposes a cheaper, smaller or step-back route as an option with its trade-off, never as a replacement.
- **R-PS-3. Non-expert questions.** Questions follow `assistant-clarify`'s materiality rules, use plain words, come in small groups ordered by consequence, and each carries why it matters and a recommended answer.
- **R-PS-4. Testable requirements.** Requirements are numbered, atomic and observable, cover failure behaviour, carry Must/Should/Could priority traced to the problem, and each has at least one binary acceptance criterion with a check method. Vague words become numbers or open decisions. The spec states what, not how.
- **R-PS-5. Out of scope and open decisions** are always present in a real spec.
- **R-PS-6. Guess marking.** Each statement is stated, sourced `(source: ...)` or `[Guess]`. A guess becomes confirmed only by the person's confirmation; the decision summary lists every open guess.
- **R-PS-7. Self-check.** Before delivery the spec is read as tester, builder and user against a fixed list (criterion per requirement, trace per Must, no unmeasured vague word, out of scope filled, guesses marked, each question answered or open).
- **R-PS-8. Document shape.** The spec opens with a decision summary in the four slots of the Workflow Decision summary rule (Ask, Decisions, Needs you, How sure); every open guess is an owed Decisions row. The spec stays Draft until the person approves it. Writing it into a repository goes through Workflow.

### Handoff

- **R-PS-9.** An approved spec maps onto Workflow's Requirement Acceptance Map: problem and success to `intended_outcome`; one entry per acceptance criterion, keeping the R-number (with a criterion suffix such as R1-a when a requirement has several), the requirement sentence and the criterion; demo checks to manual scenarios and measurements to a command or manual scenario; `source` as user request, accepted default, policy or local contract; `status` and `evidence_ref` pending; confirmed defaults and harmless guesses to `assumptions_and_defaults`; open decisions and behaviour-changing guesses to `open_material_questions`; out of scope to `non_goals`. The skill's part ends with this handoff; a later plan or build request from the approved spec is Workflow's. No new contract or field is added.
- **R-PS-10.** Spec approval authorizes no implementation; Workflow's scope, verification selection and plan approval apply unchanged. Without a repository, or for non-software products, the skill hands the spec back with a fitting next step (D-PS-3).

- **R-PS-14.** Workflow's Inspect step names this skill for a product or feature idea with no agreed requirements (D-PS-5).

### Activation and distribution

- **R-PS-11.** The description leads with the job, names the triggers (idea, spec, PRD, requirements, before build or tickets) and excludes technical plans, code changes and reviewing an existing spec. No `requires`, no `effort` or `triggers` metadata.
- **R-PS-12.** `evals/cases.json` uses schema 2.0 with three positive and three negative activation cases and four behaviour cases. The activation suite gains a `product_spec` routing row, a product-spec/workflow neighbour pair, two development and four held-out cases (D-PS-4).
- **R-PS-13.** The skill ships in the plugin; `version.txt` moves to 0.2.6.

### Boundary with Workflow

An idea with no agreed requirements goes to this skill; agreed requirements to prepare, plan or build go to Workflow, including Workflow's "intended-change idea" and technical-preparation rows. Spec writing that saves a file in a repository uses both. The `product_spec` routing row therefore lists Workflow neither as optional nor forbidden; it is excused through this skill's body directions.

## Method sources

- Problem and solution together, appetite and no-gos: Basecamp, *Shape Up*, ch. 6 "Write the Pitch" (https://basecamp.com/shapeup/1.5-chapter-06), retrieved 2026-12-11.
- Opportunity questions (objective, key results, customer problem, target market) and the value, usability, feasibility and viability risks: Marty Cagan, *Inspired* 2nd ed., ch. 35 (https://www.oreilly.com/library/view/inspired-2nd-edition/9781119387503/c35.xhtml) and SVPG (https://svpg.com/product-risk-taxonomies), retrieved 2026-12-11.
- Requirement sentence patterns (ubiquitous, When, While, Where, If/Then): EARS, Mavin et al., RE'09 (https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax).
- Requirement quality per requirement (unambiguous, verifiable, singular) and per set: the review catalog's specification row (`docs/research/review-techniques-catalog-2026-10-28.md`); the ISO/IEC/IEEE 29148 text was not retrieved there or here.
- Given/When/Then acceptance criteria: the form Workflow tickets and this repository's evals already use.

These sources motivate the method. They do not show that the skill improves results; that needs the behaviour evals in R-PS-12 to run.

## Existing behaviour to preserve

- `assistant-clarify` keeps prompt-level ambiguity; this skill calls it for mixed intents rather than duplicating it.
- Workflow's Requirement Acceptance Map shape, plan approval and Decision summary rule are unchanged and reused.
- `assistant-spike` and `assistant-research` keep their boundaries; this skill only routes to them.

## Verification

| Check | Result (2026-12-11) |
|---|---|
| `tools/skills/validate-skills.sh` | 17 skills valid (needs a UTF-8 locale such as `LANG=C.UTF-8`; with no locale the contract-reference scan fails on existing non-ASCII skills too) |
| `tools/evals/run-skill-evals.sh --validate-fixture` | 17 fixtures valid |
| `check-skill-containment.py`, operating-guidance and role-prompt parity, `sync-plugin.py --check` | Pass |
| `tools/evals/skill-activation/test_skill_activation.py` | 184 pass, 1 fails (`test_a_secret_in_a_sealed_directory_is_found_after_unsealing`), which fails the same way on main without this change |
| Held-out freeze | Refrozen 2026-12-11 with `suite.py freeze --refreeze` after the user's approval (D-PS-4); `suite.py validate` reports OK |
| Description listing size (R-DESC-7) | Total first-class description characters 4,645 before, 5,124 after (+479), far under the 40,000-character listing budget. The crowded-listing check was not run. |
| Independent review | One fresh reviewer, 2026-12-11: 3 high, 6 medium, 6 low findings; all fixed in this version except the crowded-listing run (not run) and a validator change to reject cases where a skill is both excused and forbidden (proposed, not made). |
| Behaviour evals, live activation trials | Not run |

Return to the [specification index](README.md).
