# Five-lens research briefing

Current Research v5 requires five separate sibling-blind lens agents and a newly
created independent peer, disjoint from root and lenses. Codex uses fork_turns=none
with frozen self-contained handoffs; other runtimes retain their actual supported
isolation evidence. Trusted native creation/context/source authority is required.
Unavailable isolation is incomplete. All fallback procedures/fields below are
historical v4 interpretation only; they retain original reduced-independence
verdicts and cannot certify or be relabelled as current v5 work. Explicit user
method change may choose ordinary source research without claiming five-lens
independence. Current synthesis/peer responsibilities and lens counts remain.


Use for an explicit five-lens request, or a consequential contested decision
where independent perspectives, contradiction mapping, and peer critique can
change the recommendation. Comparisons, broad topics, high stakes, or requests
for "deep understanding" alone remain source research. Explain the actual need
briefly before choosing this method.

## Method

1. **Scope.** Establish the question, relevant user context, decision criteria,
   and bounded research effort. Ask only about material missing context that
   cannot be discovered. Freeze the common scope before any lens executes.
2. **Independent lenses.** Dispatch five sibling-blind assignments, one each:
   practitioner, academic/technical expert, skeptic, economist/incentives analyst,
   and historian/pattern matcher. Each asks its own relevant question and returns
   source-backed evidence or an explicit gap, position, blind spots, and insights.
   Distinct native agents may use the same model. Capacity-bounded waves preserve
   isolation: later assignments cannot consume earlier returns or synthesis.
   Each lens runs as the `lens-researcher` role. Where the runtime has no
   installed agent of that name, which is normal for a plugin install, dispatch a
   newly created general-purpose agent and put the full text of
   [references/roles/lens-researcher.md](references/roles/lens-researcher.md)
   in its dispatch prompt.
3. **Validate evidence and follow-ups.** Check that each return answers its
   assignment and cites usable evidence. Retain every material follow-up question,
   answer or gap, sources, evidence status, and unresolved limits. No numeric
   follow-up cap applies. Inference-only/unresolved results stay weak evidence;
   do not invent sources or follow-ups to fill a template.
4. **Root synthesis.** Only after all five usable returns, the root maps
   consequential conflicts, consensus, relative evidence strength, unresolved
   questions, and missing angles. Synthesize findings, implications, and a
   recommendation calibrated to the user's goal and available evidence.
5. **Separate peer critique.** A distinct peer reviewer, separate from all five
   lens agents, checks the root synthesis for weak claims, bias/lens dominance,
   missing perspectives, and evidence that could falsify the recommendation.
   Address required revisions or downgrade claims before presenting. Preserve
   valid lens evidence if only the peer stage needs recovery. The peer runs as
   the `research-peer-reviewer` role. Where no installed agent has that name,
   dispatch a newly created general-purpose agent with the full text of
   [references/roles/research-peer-reviewer.md](references/roles/research-peer-reviewer.md)
   in its dispatch prompt.

The method triggers delegation without separate spawn consent. Current v5 has no
sequential fallback for lenses or peer review: when spawning is unavailable,
fails, or an active policy blocks it, record the run blocked/incomplete with the
actual cause and an honest gap. An explicit user opt-out may change the method to
ordinary source research; record that method change and do not present the result
as a five-lens briefing. Never mix partial delegated/root lens results and claim
an independent complete stage.

**Human-only runs.** When the result goes only to the person, each lens dispatch
prompt carries the frozen assignment: the lens kind and the frozen question,
user context, scope, decision criteria and effort bound. It asks for the lens
role's items as prose. The peer dispatch carries the frozen question, user
context and decision criteria, the five lens returns, the contradiction map,
the initial synthesis and which URLs were verified, and asks for the peer
role's items as prose. Freeze the scope before the first dispatch and keep the lenses
sibling-blind as in the method above. Such a run needs no packet digest, handoff
schema or contract load.

Check source identity, freshness, independence, and directness for each material
claim; verify decision-critical claims and every presented URL you found or
recalled per `url-verify.md`.
Current-state claims follow [research.md](research.md#current-state-claims).
Safe repository/authenticated/offline references remain valid without public
URLs. Distinguish sourced facts, inference, and candidate mechanisms. Follow-ups
and uncertain causal mechanisms retain their validation method and gaps.
Confidence follows evidence quality and conflicts, not a source count.

For high-impact finance, legal, medical, or safety decisions, keep unresolved user
context explicit. A stronger recommendation requires verified decision-critical
evidence, explicit relevant context, and peer support; otherwise investigate
further. Research does not authorize an irreversible external action.

## Structured consumer protocol (current v5; historical v4 reader)

Load `contracts/index.yaml` and selected `five_lens`, `selected_handoff`,
`current_phase`, and `completion` sets only when an existing structured v5
consumer, persisted run, or audit/eval requires that protocol. A current v5
structured result declares `producer_version: "5.0"`, and the trusted
`research_dispatch_authority` (not the research payload) carries the same
producer version, root actor, frozen source identity, five lens dispatches and the
peer dispatch. Historical v4 records keep their original selector and verdict. It retains these
canonical rules; ordinary human-only research need not manufacture its full
serialized artifact:

- Frozen five-packet set, exact LensKind coverage, shared scope/source/isolation
  literals, ordered manifest, timestamps, IDs, canonical RFC 8785 JCS preimages,
  and SHA-256 content/set digests before execution. Later mutation invalidates
  the lens stage. Every dispatch/root pass binds its assignment and set.
- Exactly five accepted result bodies/digests; perspective scan and question trace
  project those exact bodies, including source-empty unresolved results and their
  own gaps. Typed follow-ups retain every material item or one `none_needed`.
- Current input/output/phase-gate schemas define tier normalization, fixed numeric
  budgets/count-based confidence, actual usage/termination, capacity waves, historical
  v4 fallback evidence, and same-assignment schema correction under the shared task guard. These numeric rules are retained
  for compatibility fixtures, not universal research quotas. A failed lens stage
  after that repair is redispatched to newly created separate actors or blocks.
- Root-only contradiction map and initial synthesis; separate peer assignment,
  native identity (historical v4: fallback pass), canonical peer-input preimage/digest, exact accepted
  results, verified evidence, high-stakes context, and final-equal artifacts.
  `accepted`/`accepted_with_concerns` have no required revisions and unchanged
  synthesis. `revise` requires root-owned disposition for every required synthesis
  revision and matching final digest. Changes to findings/mechanisms/conflicts/map
  require fresh peer input/review; synthesis-only closure cannot cover them.
- Empty verified-source evidence is allowed with explicit gaps. Unusable peer
  status or unresolved revisions block audited completion. Recommendation and
  high-stakes bindings remain exact; no fabricated process evidence.

Keep these records in the consumed artifact. The human answer gives the useful
conclusion, sources, consequential conflicts, peer critique, and material limits;
it need not include a compulsory FIVE-LENS PROCESS EVIDENCE dump.
