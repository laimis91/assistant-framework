# AI Usage Policy

Rules for safe and effective AI-assisted development. These apply throughout all workflow phases.

## Data rules — what goes into prompts

**Never include:**
- Secrets, API keys, tokens, passwords, or credentials
- Production database connection strings
- PII (personally identifiable information) unless the task requires it and the data is anonymized/synthetic
- Customer data, financial records, or health information
- Internal security configurations or vulnerability details
- License keys or proprietary algorithms not owned by the user

**Safe to include:**
- Code from the repo being worked on
- Architecture descriptions and design documents
- Error messages and stack traces (redact any embedded credentials)
- Configuration structure (without actual secret values)
- Public API documentation and open-source references
- Test data (use synthetic/mock data, not production data)

**When uncertain:** Ask the user before including potentially sensitive content.

## AI output validation rules

### Code
- All AI-generated code must be human-reviewed before merge
- Review for correctness, not just "does it compile"
- Verify the AI didn't introduce unnecessary dependencies
- Check that error handling covers real failure modes, not just happy path
- Verify no hardcoded values that should be configuration
- Run the code — don't trust it works just because it looks right

### Tests
- Add or run tests only when selected by the canonical verification decision;
  selected manual or structural methods remain valid alternatives.
- Expected behavior comes from authoritative requirements, accepted criteria,
  current contracts, or source evidence. The agent may derive a test oracle
  from those sources; human authorship is not required. Resolve conflicts or
  material unknowns before treating an expectation as settled.
- Each selected test must distinguish the expected behavior from at least one
  plausible wrong outcome; phrase-only and tautological assertions do not
  provide evidence.
- Use a targeted mutation only when a concrete oracle concern remains, and
  record the concern and result. Do not break production code as a blanket test
  of every assertion.
- Test names must clearly state what they verify. Prefer Arrange-Act-Assert
  when it makes the behavior easier to assess.
- Prefer Arrange-Act-Assert pattern for clarity

### Documentation
- AI-generated docs must be verified against actual code
- Check that API signatures, parameter names, and return types match reality
- Verify code examples actually compile and run
- Don't blindly trust AI-generated changelogs — compare against actual diff

### Plans and architecture
- AI recommendations must be justified with reasoning, not just stated
- Verify AI's claims about existing codebase against actual code (rg, git log)
- If the AI says "this pattern is already used in the project," confirm it

## Uncertainty and hallucination handling

**The AI must:**
- Flag uncertainty explicitly: "I'm not sure about X — please verify"
- Never present guesses as facts
- Say "I don't know" rather than fabricate an answer
- Cite specific file paths when referencing existing code
- Admit when it can't verify something (e.g., runtime behaviour, external service responses)

**The human should:**
- Be skeptical of confident-sounding AI claims about unfamiliar codebases
- Verify AI's understanding of business rules against product requirements
- Question AI recommendations that seem overly complex or that introduce new patterns not in the codebase

## Tool and agent permissions

When AI has tool access (Claude Code, Codex CLI, MCP servers):

**Allowed without asking:**
- Read files, search code (rg, grep), browse directories
- Run build commands (dotnet build, npm run build, pio run)
- Run test commands (dotnet test, npm test, pio test)
- Git status, log, diff, blame (read-only git operations)

**Requires user confirmation:**
- Writing or modifying files
- Git commits, branch creation, pushes. Before the first commit on a default, protected or release branch, create a work branch, unless the person or the repository's guidance says to commit there or the repository has no commits yet; the yes to commit covers that branch
- Installing packages or dependencies
- Running scripts that modify system state
- Accessing external APIs or services

**Never allowed:**
- Accessing production systems or databases
- Modifying CI/CD pipeline configuration without review
- Deploying to any environment
- Modifying access controls or permissions
- Sending emails, messages, or notifications on behalf of the user

Creating, changing or switching on the user's own task, setting or automation that
they asked for is the requested change, not a deployment; the confirmation items
above still apply. It is a deployment when it reaches production or other people.

In an unattended run ([unattended runs](unattended-runs.md#writes)), the write
kinds the setup lists need no confirmation, and the run's questions, run reports
and minimal note are its own authorized posts, not messages on the user's
behalf. Its plan covers the confirmation items above that it lists inside the
work tree: writing files, commits, branches, installs, and build or test
scripts, but never code or a dependency that comes from a fork, from commits
someone other than the run pushed after the selecting label or assignment, or
only from the issue text or a page it links; committing or pushing such code
where CI would run it counts as running it. Those are asked of the owners, and
only an owner's reply approves them, never a label or assignment. Changing a
label, status or field, or writing a command a bot acts on, is asked of the
owners unless [the rule for such
changes](unattended-runs.md#labels-status-fields-and-commands) makes it a
listed write, and one that starts a deploy is a deploy, which the list above
never allows. Other
external calls and scripts that change system state are asked of the owners
too. Only an owner approves these, as [unattended
runs](unattended-runs.md#writes) describes.
Reading the platforms the setup names needs no confirmation.
The "Never allowed" list stays in force: an owner's approval does not open
those items in a Workflow run, so such a step is prepared, handed over, and the
post says who must run it.
