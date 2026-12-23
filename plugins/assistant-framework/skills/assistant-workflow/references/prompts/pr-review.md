# Code Quality Review Checklist (Stage 2)

Load this during Stage 2 of the review cycle. This is the code quality gate of the final acceptance review, whose same batch also covers the spec obligations in `references/prompts/spec-review.md`. It does not replace Stage 3 QA Evaluation, which checks acceptance, Done Contract, verification evidence, scoped domain quality, score progression, and final result when QA is required.

## When to use

Run this after all build steps complete and tests pass. Audit mode performs one
pass. Review-fix mode performs the initial review, fixes and validation, then
one fresh re-review by default. Round 3+ requires an evidence-backed
`additional_round_reason`. A round, 2 included, that replaces a batch that was
incomplete or invalidated with none of its findings fixed records
`incomplete_coverage`. The loop uses the shared task guard with no cumulative round ceiling. You do not need
user input between valid review rounds.

For small tasks, do a quick pass through the "must-check" items only. For medium+ tasks, work through the full checklist.

## Later review rounds

Each round uses a new reviewer with the same evidence-based confidence and
severity standards. After fixes:

- Discovery passes get the current snapshot and scope, with no earlier findings.
- Only the `closure_verification` pass, or the single fresh re-review of light work,
  gets the fixed findings. The structured path passes them as `previously_fixed`; a
  compact review passes rows of `aggregate_finding_id` and `description`. That
  reviewer checks every one against the current code and reports an incomplete or
  regressed fix again under its original finding ID.

Dispatch and return fields follow assistant-review's
[review loop](../../../assistant-review/references/review-loop.md) and
[handoffs](../../../assistant-review/contracts/handoffs.yaml).

## Review process

1. Re-read the approved plan, or the carried Discover scope/criteria when `plan_mode=none`
2. Diff the changes: `git diff main...HEAD` (or appropriate base branch)
3. Walk through each checklist section below
4. Produce the output: issues grouped by severity

## Checklist

### Correctness (must-check)

- Does the code do what the plan says? Compare each plan step to its implementation.
- Are there plan steps that weren't implemented? (missing functionality)
- Are there code changes not in the plan? (scope creep — flag for approval)
- Do all conditional paths have tests or explicit justification for skipping?
- Edge cases from the plan's risk section — are they handled in code?

### Architecture (must-check)

- Does the change respect project layer boundaries?
  - Domain: no dependencies on Infrastructure, UI, or framework types
  - Application: depends on Domain, not on Infrastructure
  - Infrastructure: implements Application interfaces
  - UI/Presentation: depends on Application, never on Infrastructure directly
- Are new files in the correct folders per project conventions?
- Does the change follow existing patterns? (e.g., if other services use constructor DI, don't use service locator)
- Any new cross-layer dependencies introduced? (flag for review)

### Error handling

- Are failure modes handled, not just the happy path?
- Do errors return structured responses? (not raw exceptions to callers)
- Are external calls (HTTP, DB, file IO) wrapped in appropriate error handling?
- Is there retry logic where appropriate? (idempotent operations only)
- Are errors logged with enough context to diagnose? (but no PII in logs)

### Security

- No secrets, API keys, or credentials in code (including test code)
- No SQL string concatenation — parameterized queries or ORM only
- User inputs validated before use
- No PII in logs or error messages
- Auth checks present on new endpoints/actions
- No `[Authorize]` missing on controllers/actions that need it (or equivalent for your framework)

### Tests

- Do tests verify behaviour, not implementation details?
  - Good: "returns 404 when item not found"
  - Bad: "calls _repository.GetById exactly once"
- Can the tests actually fail? (mentally break the code — would the test catch it?)
- Are test names descriptive enough to understand the scenario without reading the test body?
- No hardcoded paths, ports, or timestamps that will break in CI
- No test interdependencies (order-dependent or shared mutable state)
- Missing tests: any code paths with no test coverage that should have it?

### Readability

- Clear naming: methods say what they do, variables say what they hold
- No magic numbers or strings — use named constants, or a plain value enum that does not select behaviour
- Comments explain "why," not "what" (code should explain "what")
- No dead code, commented-out code, or leftover debug statements
- Consistent formatting with the rest of the codebase

### Cognitive Complexity (any language, advisory)

For changed functions with nested branches or loops, estimate cognitive
complexity by hand with assistant-review's
[cognitive-complexity method](../../../assistant-review/references/cognitive-complexity.md).
No tool or runtime is needed.

- Report the estimate with the counted lines so it can be checked.
- Around 15 (SonarQube's default) is a pointer for where to look, not a gate.
  No estimate blocks a merge by itself; a complexity finding is should-fix at most
  unless it hides a correctness, security or testability defect.
- Common fixes: guard clauses or early returns, extracted helpers for nested
  loop bodies, named predicates for mixed boolean conditions, table or
  polymorphic dispatch for long branch chains.

### Performance (medium+ tasks)

- No N+1 queries (loading related data in a loop instead of batch/join)
- No unbounded collections (missing pagination, limits, or caps)
- No blocking calls in async paths (`Task.Result`, `.Wait()`, `Thread.Sleep` in async)
- No unnecessary allocations in hot paths
- Any new database queries have appropriate indexes?
- Caching: is it needed? If used, what's the invalidation strategy?

## Output format

```markdown
### Quality Review #[N]: [task name]

**Overall:** [ready to merge / needs fixes / needs rework]

#### Must-fix (blocks merge)
1. [file:line] — [issue description]
2. ...

#### Should-fix (merge but follow up)
1. [file:line] — [issue description]
2. ...

#### Nits (optional improvements)
1. [file:line] — [suggestion]
2. ...

#### Positive notes
- [things done well worth calling out]
```

## After review (autonomous loop behavior)

- **Must-fix items:** fix immediately, then re-review (next loop round)
- **Should-fix items:** fix immediately alongside must-fix items (don't defer — our experience shows these are real issues worth fixing)
- **Nits:** do NOT fix — note them but exit the loop. Nits don't justify another round.
- **No findings:** exit loop, write Final Result: CLEAN
- **Shared semantic stagnation or actual authority/resource blocker with unresolved findings:** retain evidence, write Final Result: HAS_REMAINING_ITEMS, and report the concrete unblock condition
- If significant drift from plan: stop and flag for re-approval before continuing

## Review discipline — receiving feedback

When implementing fixes from the independent review (author self-checks may add findings but never substitute for it):

### Do
- **Fix silently.** The code itself shows you heard the feedback. No commentary needed.
- **Verify before implementing.** Re-read the finding against the actual codebase — is it correct for this specific project?
- **Address blocking issues first**, then simple fixes, then complex ones. Test each individually.
- **Push back with technical reasoning** when a finding is wrong — e.g., violates YAGNI, conflicts with prior decisions, or misunderstands context.
- **One fix at a time.** Apply, test, confirm, next.

### Don't
- **No performative language.** Never write "Great catch!", "You're absolutely right!", "Excellent point!" — these are noise. Just fix it.
- **No partial implementation.** If a finding is unclear, investigate fully before acting. Items may be related — partial understanding leads to wrong fixes.
- **No assumptions about intent.** If review feedback is ambiguous, clarify first (or re-read the plan).
- **No defensive responses.** If you disagree, state the technical reason and move on.

### When external review feedback arrives (from the user)

1. Read all feedback completely before acting
2. Restate the requirement in your own words (in the plan file or task journal when there is one)
3. Check each item against actual codebase state
4. Assess technical soundness for this specific project and stack
5. Implement one item at a time with testing after each
6. If feedback contradicts the plan, flag it — don't silently deviate
