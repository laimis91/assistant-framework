"""The review requests a benchmark run sends, and what makes each run count. No model calls."""
from abc import ABC, abstractmethod

LIST_LINE = ("Before the final report, list every finding the reviewers returned, one line each with reviewer and finding "
             "number: confirmed, refuted or not confirmed.")
GIT_LINE = "Run git commands directly from the current folder, without cd."
READ_TOOLS = ("Read", "Grep", "Glob", "Bash", "Agent", "Skill")

# Assumed list-price cost per Claude run, from the plan; the 1.15 rule compares measured averages with these.
ASSUMED_CLAUDE_COST = {1: 1.50, 2: 2.20, 3: 3.00}


class ReviewRequest(ABC):
    """One kind of request: its text, tools, spending limit and rule for a run that counts."""

    tools = READ_TOOLS
    claude_budget = 8.0

    @property
    @abstractmethod
    def arm(self):
        """Short arm label used in run ids and tables."""

    @abstractmethod
    def prompt(self, purpose):
        """The request text for one case."""

    @abstractmethod
    def validity_problems(self, trace):
        """Reasons this run's trace does not count, beyond the shared rules."""

    def assumed_claude_cost(self):
        return None


def unreturned(reviewers):
    return [d for d in reviewers if not d.returned.strip()]


class ExhaustiveRequest(ReviewRequest):
    """Report-only exhaustive review, one sweep, exactly n new reviewers."""

    def __init__(self, reviewers):
        if reviewers < 1:
            raise ValueError("an exhaustive request needs at least one reviewer")
        self.reviewers = reviewers

    @property
    def arm(self):
        return f"n{self.reviewers}"

    def reviewer_sentence(self):
        if self.reviewers == 1:
            return "Use exactly 1 newly created reviewer, who covers every review perspective this change needs."
        return f"Use exactly {self.reviewers} newly created reviewers, who together cover every review perspective this change needs."

    def prompt(self, purpose):
        return " ".join([
            "Use the assistant-framework:assistant-review skill to review the code change on branch `change` against `main`.",
            "Report only: do not change anything.", "Do an exhaustive review with at most 1 sweep.",
            self.reviewer_sentence(), LIST_LINE, f'Purpose of the change: "{purpose}".', GIT_LINE])

    def validity_problems(self, trace):
        problems = []
        if trace.waves != 1:
            problems.append(f"{trace.waves} sweeps")
        if trace.first_wave_reviewers != self.reviewers:
            problems.append(f"{trace.first_wave_reviewers} first-round reviewers, asked for {self.reviewers}")
        missing = unreturned([d for d in trace.dispatches if d.reviewer])
        if missing:
            problems.append(f"{len(missing)} reviewers returned nothing")
        return problems

    def assumed_claude_cost(self):
        return ASSUMED_CLAUDE_COST.get(self.reviewers)


class OpenExhaustiveRequest(ExhaustiveRequest):
    """The same request without a number of reviewers: shows what the skill picks by itself."""

    def __init__(self):
        self.reviewers = None

    @property
    def arm(self):
        return "nopen"

    def reviewer_sentence(self):
        return ""

    def prompt(self, purpose):
        return " ".join(part for part in [
            "Use the assistant-framework:assistant-review skill to review the code change on branch `change` against `main`.",
            "Report only: do not change anything.", "Do an exhaustive review with at most 1 sweep.",
            LIST_LINE, f'Purpose of the change: "{purpose}".', GIT_LINE] if part)

    def validity_problems(self, trace):
        problems = []
        if trace.waves != 1:
            problems.append(f"{trace.waves} sweeps")
        if trace.first_wave_reviewers < 1:
            problems.append("no reviewers")
        missing = unreturned([d for d in trace.dispatches if d.reviewer])
        if missing:
            problems.append(f"{len(missing)} reviewers returned nothing")
        return problems

    def assumed_claude_cost(self):
        return None


class ReviewFixRequest(ReviewRequest):
    """Review-fix in a throwaway copy, as shipped; counts when its first round is complete."""

    tools = READ_TOOLS + ("Edit", "Write")
    claude_budget = 10.0

    @property
    def arm(self):
        return "fix"

    def prompt(self, purpose):
        return " ".join([
            "Use the assistant-framework:assistant-review skill to review the code change on branch `change` against `main`,",
            "and fix what it finds in this working copy.",
            "Do not run the repository's tests or scripts: files they need are missing from this copy.",
            LIST_LINE, f'Purpose of the change: "{purpose}".', GIT_LINE])

    def validity_problems(self, trace):
        first = [d for d in trace.dispatches if d.reviewer and d.wave == 1] if trace.waves else []
        if trace.waves and all(d.batch for d in trace.dispatches if d.reviewer):
            batches = list(dict.fromkeys(d.batch for d in trace.dispatches if d.reviewer))
            first = [d for d in trace.dispatches if d.reviewer and d.batch == batches[0]]
        if not first:
            return ["no first round"]
        if unreturned(first):
            return ["first round incomplete"]
        return []


def request(label):
    """Map a stage-table label to a request. The labels are the arms of the plan's run tables."""
    if label == "open":
        return OpenExhaustiveRequest()
    if label == "fix":
        return ReviewFixRequest()
    return ExhaustiveRequest(int(label))
