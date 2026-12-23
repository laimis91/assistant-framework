# Review Rubric

Structured scoring system for evaluator calibration. Replaces open-ended "find issues" with weighted dimensions and anchored examples.

## When to Use

- **Medium+ scope**: Full rubric scoring required — reviewer scores all 5 dimensions
- **Trivial/small scope**: Rubric scoring optional — reviewer may skip if review is a single-round clean pass
- **Audit mode**: Score but do not act on thresholds (report only)

## Dimensions

| Dimension | Weight | What It Measures |
|---|---|---|
| **Correctness** | 0.30 | Bugs, logic errors, edge cases, acceptance criteria met |
| **Code Quality** | 0.20 | Readability, naming, maintainability, SOLID structure per review-principles.md, and KISS/DRY/YAGNI where they reduce real risk |
| **Architecture** | 0.20 | Layer boundaries, dependency direction, pattern consistency |
| **Security** | 0.15 | Injection, auth bypass, data exposure, OWASP top 10 |
| **Verification Evidence** | 0.15 | Selected verification methods, evidence quality, material gaps, and test quality when tests were selected |

## Clean-Code Principle Lens

Before scoring Code Quality and Architecture, load `references/review-principles.md`. Apply SOLID, KISS, DRY, YAGNI, and readability as concrete risk lenses. Do not score down for acronym-only preferences; score down when the reviewed material shows evidence of duplicated knowledge, speculative abstraction, hidden coupling, needless complexity, brittle responsibilities, or readability/maintainability drag.

## Score Anchors

Each dimension is scored 1-5. Use these anchors to calibrate:

### Correctness (weight: 0.30)

| Score | Anchor |
|---|---|
| **5** | All acceptance criteria met. Edge cases handled. No bugs found. Error paths are correct. |
| **4** | Core logic correct. Minor edge case missed but no user-facing impact. |
| **3** | Happy path works. 1-2 edge cases unhandled that could cause issues under specific conditions. |
| **2** | Core logic has a flaw that would manifest in normal usage. Regression risk. |
| **1** | Fundamental logic error. Would fail basic smoke testing. |

### Code Quality (weight: 0.20)

| Score | Anchor |
|---|---|
| **5** | Clear, self-documenting code. Names, control flow, responsibilities, and abstractions make intent easy to recover. SOLID structure is followed; KISS/DRY/YAGNI are applied where they reduce real risk. |
| **4** | Readable and maintainable. Minor inconsistency or localized complexity, but no duplicated knowledge, speculative abstraction, or unclear responsibility that would meaningfully slow future change. |
| **3** | Works but some areas are hard to follow. Mixed abstraction levels, unclear names, mild duplication of knowledge, or slightly overbuilt seams create maintenance friction. |
| **2** | Multiple code smells. Large/mixed-responsibility units, misleading names, copy-paste business rules, unnecessary indirection, or speculative branches create concrete change risk. |
| **1** | Unmaintainable. Tangled logic, hidden state, broad interfaces, magic values, duplicated rules, or future-only architecture make safe modification impractical. |

### Architecture (weight: 0.20)

| Score | Anchor |
|---|---|
| **5** | Follows existing patterns, except type-code behaviour selection, which is refactored rather than extended. Correct layer placement. Dependencies point inward. |
| **4** | Mostly aligned. One minor boundary concern (e.g., a helper in the wrong layer but low impact). |
| **3** | Works but introduces a new pattern where existing one applies. Or bypasses a layer for convenience. |
| **2** | Layer violation that will cause coupling issues. Domain depends on infrastructure. |
| **1** | Ignores project architecture entirely. Business logic in UI, SQL in controllers, circular deps. |

### Security (weight: 0.15)

| Score | Anchor |
|---|---|
| **5** | No security concerns. Inputs validated. Auth checked. Sensitive data handled correctly. |
| **4** | Secure by default. Minor hardening opportunity (e.g., could add rate limiting, not critical). |
| **3** | No active vulnerability but missing defense-in-depth (e.g., no input validation on internal API). |
| **2** | Exploitable vulnerability under specific conditions (e.g., SQL injection via crafted input). |
| **1** | Open vulnerability. Auth bypass, credential exposure, injection with no mitigation. |

### Verification Evidence (weight: 0.15; output key remains `test_coverage`)

| Score | Anchor |
|---|---|
| **5** | The selected methods address material claims with current, discriminating evidence; tests are meaningful and maintainable when selected; no material evidence gap is hidden. |
| **4** | Selected evidence is sound with one bounded noncritical gap, clearly recorded in the assessment. |
| **3** | Evidence supports the main claim but leaves a material boundary or scenario uncertain; the limitation is explicit. |
| **2** | Evidence is weak, stale, or poorly matched to selected claims, or tests selected for the change do not distinguish plausible wrong behavior. |
| **1** | Selected verification was skipped or misrepresented, or no available evidence supports the material claim. Absence of tests alone is not a failure when another selected method is adequate. |

## Calculating the Weighted Score

```
weighted_score = (correctness * 0.30) + (quality * 0.20) + (architecture * 0.20)
               + (security * 0.15) + (coverage * 0.15)
```

Example: correctness=4, quality=3.5, architecture=4, security=5, coverage=3
```
= (4 * 0.30) + (3.5 * 0.20) + (4 * 0.20) + (5 * 0.15) + (3 * 0.15)
= 1.20 + 0.70 + 0.80 + 0.75 + 0.45
= 3.90 → REFINE
```

## Threshold Actions

| Weighted Score | Action | What Happens |
|---|---|---|
| **4.00 or more** | **PASS** | Supports the findings-based exit. Minor nits remain non-blocking. |
| **3.00 to below 4.00** | **REFINE** | Prioritizes existing evidence-backed findings. If none exist, record the score as residual risk and exit with the bounded claim. |
| **Below 3.00** | **PIVOT** | Flag the evidence and strategy concern to the orchestrator. Another review pass still needs an allowed new-evidence reason. |

A score below threshold alone does not authorize round 3 or later. Rubric scores calibrate focus and residual risk; they do not manufacture findings, prove correctness, or justify repeated review without new evidence.

### Stable standards across rounds

Use the same severity, confidence and score anchors at every positive round
ordinal. Scores describe residual risk; PASS/REFINE/PIVOT are diagnostic labels,
not continuation authority. A low score or changing finding count cannot force
another pass, stop productive work, or manufacture findings. Apply the common
task guard using durable acceptance gains and useful new evidence.

## Reviewer Scoring Instructions

So that scores can be compared between passes, the reviewer scores this way:

1. **Score each dimension independently** — do not let one dimension's score influence another
2. **Reference specific code** — each score must cite at least one example from the reviewed material
3. **Use the anchors** — pick the anchor that most closely matches, then adjust +/- 0.5 if between anchors
4. **Never score higher than evidence supports** — when uncertain, round down
5. **Weight security appropriately** — a single critical vulnerability caps the weighted score at 2.0 regardless of other dimensions
6. **Apply principle checks with evidence** — use `references/review-principles.md`, but report SOLID/KISS/DRY/YAGNI/readability issues only when tied to concrete risk and the smallest durable fix

## Rubric Override: Critical Findings

Certain findings override the rubric score regardless of dimension scores:

| Finding Type | Effect |
|---|---|
| Active security vulnerability (exploitable) | Weighted score capped at 2.0 |
| Data loss risk | Weighted score capped at 2.0 |
| Build-breaking change | Weighted score capped at 1.0 |
| Test suite broken by changes | Weighted score capped at 2.5 |

When several apply, the lowest cap wins. A cap never raises a score, and the
action follows the capped score.

## Output Format

The reviewer returns rubric scores in this structure:

```yaml
rubric_scores:
  correctness: 4.0
  code_quality: 3.5
  architecture: 4.0
  security: 5.0
  test_coverage: 3.0
  weighted_score: 3.90
  action: REFINE
  score_justification:
    correctness: "All CRUD operations correct. Edge case: bulk delete with empty list not handled (line 45)."
    code_quality: "Consistent naming. OrderService.Process() at 85 lines is borderline but acceptable."
    architecture: "Clean layer separation. Repository pattern matches existing conventions."
    security: "No user input reaches SQL. Auth middleware correctly applied to all new endpoints."
    test_coverage: "Happy path tested. Missing: concurrent access test for shared state in OrderCache."
```

Include `critical_override` only when a critical finding caps the score, as a string describing that override (for example, `Active SQL injection in SearchController:92 — caps score at 2.0`). Omit the field when no override applies.
