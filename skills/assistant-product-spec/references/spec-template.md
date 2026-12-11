# Product spec template

Fill every section that applies; drop a section only when it truly does not
apply to this product, and never drop Out of scope or Open decisions. Mark
guesses `[Guess]` and sourced facts `(source: ...)` as SKILL.md section 6 says.

```markdown
# <Product or feature name>: product spec

Status: Draft | Approved <date> · Owner: <person> · Last updated: <date>

## Decision summary

- **Ask**: <what the person needs to decide now, your recommendation, and
  whether it can be undone>. Remove once nothing awaits them.
- **Decisions**: one row per decision. Owed rows name the options and the
  recommendation; made rows give their date. Every open `[Guess]` is an owed
  row ("Confirm: <guess>", with its section), so the person can confirm all
  guesses in one pass.
- **Needs you**: actions only the person can take (ask customers, get a
  quote, check a regulation).
- **How sure**: what is not verified (user demand, feasibility, cost) and
  what would change the recommendation.

## 1. Problem

- **For**: <main users; others affected>
- **Problem**: <what they are trying to do and what goes wrong today>
- **Today they**: <current workaround, the baseline to beat>
- **Why now**: <trigger or objective>

## 2. Goals and success

| Goal | Measure | Target | How measured |
|---|---|---|---|
| <outcome> | <observable metric> | <number and timeframe> | <analytics, survey, bench test...> |

**Appetite**: <time, money or effort the person will spend on this version>

## 3. Users and key scenarios

One short scenario per main user: who, situation, what they do, what they get.

## 4. Assessment

- **Value**: <evidence users want it, or the cheapest way to find out>
- **Usability**: <main risk>
- **Feasibility**: <main unknown; spike or research needed?>
- **Viability**: <cost, legal, safety, business fit>
- **Alternatives considered**: <existing tool, smaller first version,
  step back first>, and why this spec does or does not take them.

## 5. Requirements

| ID | Priority | Requirement | Traces to |
|---|---|---|---|
| R1 | Must | When <situation>, <the product> shall <response>. | Problem / Goal 1 |
| R2 | Must | If <failure>, <the product> shall <safe response>. | Problem |
| R3 | Should | <The product> shall <quality> within <threshold>. | Goal 1 |

## 6. Acceptance criteria

| ID | Criterion (pass/fail) | Checked by |
|---|---|---|
| R1-a | Given <state>, when <action>, then <observable result>. | Test / demo / measurement / inspection |
| R2-a | Given <failure state>, when <action>, then <result>. | ... |

## 7. Out of scope

- <what this version deliberately does not do, and why>

## 8. Constraints and existing behaviour to keep

- <platform, budget, deadline, regulation, materials, interfaces>
- <current behaviour that must not change (source: ...)>

## 9. Risks and rabbit holes

- <hard part> → <how the spec limits it, or the open decision it needs>

## 10. Open decisions

| # | Decision | Options | Recommendation | Blocks |
|---|---|---|---|---|
| D1 | <question> | <A / B> | <A, because...> | <R-ids or next step> |
```

## Notes

- Keep the decision summary consistent with the body: the edit that records a
  decision also updates its row and removes the `[Guess]` mark in the body.
- A small feature may use a short spec: Problem, Requirements with criteria,
  Out of scope, Open decisions. Size never removes guess marking.
- Acceptance IDs (R1-a, R1-b) let a later plan and tests point at exactly
  which criterion they prove.
