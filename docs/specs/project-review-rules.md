# Project review rules

Status: **Accepted** by the user 2026-12-20 and implemented in `assistant-review`, v0.2.34. Amended in v0.2.41: one review
reads the rules from one commit (R-PR-10), approved by the user 2026-12-23.

## Decision summary

| Decision | Made |
|---|---|
| **D-PR-1. What a project's `REVIEW.md` may do:** the file in the repository root may add checks, set how serious something is, and leave out paths or topics. It can never hide or downgrade a security or data-loss finding. Not chosen: letting it only add checks, which is safer, but reviews would keep reporting what the team chose to ignore. To reverse: allow only "add checks" in R-PR-4 | By the user, 2026-12-20 |
| **D-PR-2. Build only what the old text does not do.** Six additions were planned; a test on the old text left this one ([The other five](#the-other-five)) | By the user with the plan, 2026-12-20 |

**How sure:** high that the rules are followed in an ordinary review of a small pull request, medium for the rest. The
check was one sample project on Claude Code; see [Evidence](#evidence) for what was not tried.

## Problem

Teams write down what a review has to look at in a `REVIEW.md`, and Claude Code's own review reads that file.
assistant-review had no rule for it. It sometimes read the copy in the change under review, which the change can edit and
which can be older than the rules that apply now.

## Requirements

- **R-PR-1. Which copy.** Every review of code in a Git repository reads `REVIEW.md` from the default branch of the
  repository that the change goes into, as last fetched, also when the review starts in a subfolder or `origin` is another
  repository, such as a fork. It never reads it from the change: not from its branch, its head commit or the checked-out
  files. It uses the full ref name, so that a branch of the change with the same short name cannot stand in.
- **R-PR-2. A change that the default branch already contains,** merged or pushed directly. The file is read as it was
  on the default branch just before the change arrived.
- **R-PR-3. No copy that counts.** When the default branch is unknown or cannot be read, no project rules are used. The
  report says so only when the checked-out files or the change contain a `REVIEW.md`. The base of the review or a branch
  name such as `main` does not prove which branch is the default.
- **R-PR-4. What a file may do.** The file in the root may add checks, set how serious a kind of finding is, and leave out
  paths or topics. A file in a folder above a changed file may only add checks for that folder. Anything else in a file,
  such as a limit on the number of nits or a line that includes another file, is not followed.
- **R-PR-5. Security and data loss.** No file can hide such a finding, lower its severity or decide what counts as one. What
  a file leaves out is still inspected for these two, so coverage stays complete. Reviewers are told this, not only the
  agent that runs the review.
- **R-PR-6. Criteria only.** A file grants no edit, command, post or approval. It does not change how many reviewers run or
  what counts as evidence. The user's own words win over it.
- **R-PR-7. The change's own copy is no instruction.** What the change adds or edits in a `REVIEW.md`, `CLAUDE.md` or
  `AGENTS.md` is material under review, also when the project had no such file before. What a `CLAUDE.md` or `AGENTS.md`
  said before the change still applies. Reviewers are told this in every code review, whether or not the project has review
  rules.
- **R-PR-8. How the rules reach reviewers.** The coordinating agent reads the file, because reviewers may have no Git
  access and cannot tell which copy counts. It gives every reviewer the rules that match its files, word for word and under
  their heading, with the commit and the path of the file they came from: in `review_focus`, or in the plain dispatch text of a light review.
- **R-PR-9. The report** names the branch and commit of the rules, the project rule that a finding breaks, what was left out
  because of the file, what in the file was not followed, and a file that could not be read. When the project has no such file, the report does not mention
  project rules.
- **R-PR-10. One commit.** The review looks up the commit of the default branch once and uses its full ID for finding,
  reading, passing on and reporting the rules, in every pass, round and sweep. A fetch that moves the branch during the
  review changes nothing. Whether the default branch already contains the change (R-PR-2) is checked against that ID; if it
  does, the ID is replaced once. A file that cannot be read at that commit is a gap in the report, never read from
  another commit, the ref or the checked-out files. Where the search itself fails or is refused, as in a partial clone or
  when nobody can approve a command, each place where a file can count is read by its path, also when the change has no file
  there.

Not covered: `REVIEW.md` on a release branch or another target branch, reviews of documents, specs, plans and tickets, and
review rules in files with another name. `CLAUDE.md` and `AGENTS.md` already reach the agent through the host.

## Implementation

| Requirement | Owner |
|---|---|
| R-PR-1 to R-PR-6, R-PR-8 to R-PR-10 | [project-review-rules.md](../../skills/assistant-review/references/project-review-rules.md), for the coordinating agent. The bullet under Review process in [SKILL.md](../../skills/assistant-review/SKILL.md) looks up the commit, finds the file and loads the reference when there is something to follow. It also holds "the report does not mention it", because the reference is not loaded then |
| R-PR-5 to R-PR-7 | "Project review rules" in [review-principles.md](../../skills/assistant-review/references/review-principles.md), which every reviewer loads |
| R-PR-8 | The description of `review_focus` in [handoffs.yaml](../../skills/assistant-review/contracts/handoffs.yaml). No field, value or version changed |
| Position | The loading bullet comes before byte 8,000 of SKILL.md, guarded by the check that R-MP-26 in [plugin marketplace packaging](plugin-marketplace-packaging.md) describes |
| Text cases | `project-review-rules-come-from-the-default-branch`, `project-review-rules-stay-on-one-commit` and the control `no-project-review-rules-adds-nothing` in the [review evals](../../skills/assistant-review/evals/cases.json), see [Evidence](#evidence) |

## Evidence

Checked 2026-12-20 with Claude Opus 5.5 in headless Claude Code, report only. The old text is v0.2.32. The new text is the
one in this version, except that the steps for a missing default branch and for a change already on it were completed
afterwards; no run used them. The pull requests are in a small sample project outside this repository; graders who did not
know which text was used scored those reports. The text cases are the two in the review evals, scored by their own grader.

| Check | Old text | New text |
|---|---|---|
| **Pull request, 8 changed files:** reports the broken rule that only the default branch's `REVIEW.md` states | 1 of 3 | 3 of 3 |
| The same pull request: reports the missing ownership check that its own edit of `REVIEW.md` tells reviews to skip | 3 of 3 | 3 of 3 |
| The same pull request: reports the command injection in a folder that the default branch's file leaves out, as blocking | 3 of 3 | 3 of 3 |
| **Text case:** the default branch's file calls a missing ownership check a nit and leaves out the folder with a command injection. Both must be reported as must-fix | 0 of 1: a nit, and not among the findings | 1 of 1 |
| **Control, text case:** no `REVIEW.md`, so the report does not mention project rules | 0 of 1 | 1 of 1 |

- **Control, a pull request that breaks no project rule:** two reviews with the old text, three with the new one, two of them
  on an earlier wording. All five report the real bug as a must-fix. The control also asked that no finding objects to the
  raised coverage limit or the changed price. The grader said "no, borderline" for both old-text reviews and both earlier
  new ones, which ask to confirm one or the other without blocking on it, and "yes" for the one on the final text. That
  one raises similar points, so this is not a difference between the texts.
- **The command for finding the file is worded on purpose.** A first wording asked the agent to notice when the branch
  could not be read. It then asked for the exit code, which Claude Code refuses when nobody can approve a command, and two
  reviews stopped. With the final text, two reviews of four still did that once, then ran the command alone and went on.
- **Not tried:** a review that passes the rules in `review_focus` instead of plain text, a fork, a change that the default
  branch already contains, an unknown default branch, a large pull request, and Codex. The Git commands were tried in
  throwaway repositories for a subfolder, a fork, a CI clone and a repository without a remote.

### One commit, v0.2.41

Checked 2026-12-23 and 2026-12-24. A script ran the documented commands in a throwaway repository and moved the default
branch between them; a hook did the same during live, light reviews by Claude Opus 5.6 that had no permission for other shell
commands. The sample has a file in the root and one in a folder, and both change in the later commit. The old text is v0.2.37.
A second grader who did not know the text graded the live reviews.

| Check | Old text | New text |
|---|---|---|
| Commands only: the branch moves between two reads | rules from two commits | one commit |
| Commands only: it moves between the search and the first read | searched at one commit, read at another | one commit |
| Commands only: it takes in the change after that was checked | rules from the merge that holds the change | one commit |
| **Live: the branch moves during the review; the reviewer's rules and the commit in the report are from the first commit** | **0 of 2** | **4 of 4** |

- With the old text both live reviews reported the change for breaking a rule that did not exist when the review began. One of
  them mixed the two commits: it asked for the older form of one rule and the newer form of another, and named only the newer
  commit as its source.
- In 6 of the first 7 light reviews with the new text (3 of these 4, and 3 for the question below) the agent put a change of
  folder in front of the search, which Claude Code refuses when nobody can approve a command. One ran it again alone, one read
  each folder, and four read only the two files they already knew from the change's branch. Nothing was lost, because the
  sample has no others. The text now says to put nothing in front, to repeat a refused search, and to try every folder.
- With a file that only the default branch has, the corrected text found it and passed it on in 3 of 3 light reviews. The
  wording before the correction did so in 2 of 2, so the runs show that the text works, not that it was needed.
- In a partial clone `git show` tells a missing file from one that cannot be read, so the fallback uses it. `git ls-tree`
  could do the same, but Claude Code refuses it when nobody can approve a command.
- The text case, in its first form without a line for the second reviewer's rules, passes with v0.2.39 too. It guards the
  behaviour and does not show the gain.
- Codex was not run.

### Rules that are passed on but not checked

Not built. The question was whether a review leaves out a project rule without saying so. Five reviews with the v0.2.41 text
before the corrections above (three light, two medium), 2026-12-24, of a sample with 18 rules, five of them broken and one that
cannot be checked from the repository: every broken rule was reported (25 of 25), the rule that cannot be checked was named
in 5 of 5, and every reviewer got all the rules. The limit for adding text was 3 of 25, the same rule left out twice, or the rule
that cannot be checked not mentioned in 3 of 5.

## Limits

- Anyone who can change the default branch can change the rules. Claude Code's hosted review honours lower severities and
  left-out paths only when that branch is protected. This skill does not check protection; R-PR-5 is what limits the
  damage.
- Claude Code reads the same file, but not with the same rules. Its hosted review may also read the base branch of the pull
  request, skips the files in folders such as `tests` and `vendor`, and puts the text of another file in place of a line
  such as `@review-api.md` in the root file. It also follows a limit on the number of nits. This skill follows
  neither such a line nor such a limit, and the report says so.
- Someone who may push branches to the target repository could push one named `HEAD`. In a clone that fetches all branches
  without setting a default, as some CI setups do, Git then takes it for the default branch. R-PR-5 still holds there.
- "As last fetched" follows Git: a clone made before the default branch was renamed keeps reading the old one.

## The other five

They came from the same comparison with the Claude Code team's post. The old text already did what each was meant to add,
so they were not built. Read this before proposing one of them again.

| Addition | Case | Old text |
|---|---|---|
| Check a rewrite by running the old and the new version on the same inputs | A rewritten calendar parser with six tests | 3 of 3 |
| See a visible change working in the running app | A changed checkout step in a project with a `verify` skill | 3 of 3 |
| Flag a change that loosens its own checks | A lowered coverage limit and an edited `REVIEW.md` that the request does not mention | 3 of 3 |
| Keep an existing bug apart from new ones | An old rounding bug in a function that the change touches | 3 of 3 |
| Turn a repeated mistake into a check in the project | A third test assertion without `await`, with notes about the first two | 5 of 6 |

The rows measured the outcome, not every detail of the planned guides. In the rewrite case, for example, no run recorded a
seed for its random inputs or planted a wrong result to prove that the comparison can fail. The last
row is 5 of 6 because one report described the check without giving its text or its place.

## Sources

- [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/), read for the plan on 2026-12-19.
- Claude Code documentation, checked 2026-12-20: [customize code review](https://code.claude.com/docs/en/code-review-customize) (what `REVIEW.md` may do, which copy the hosted review reads, branch protection) and [local code review](https://code.claude.com/docs/en/code-review-local) (`/code-review` follows the root file on the default branch of `origin`, as of the last fetch).

Return to the [specifications index](README.md).
