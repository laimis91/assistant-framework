# Source research

Use direct source research for ordinary factual questions, comparisons, and
requests for understanding. Choose the smallest search that can answer the
material question; a tier name is an effort cue, not a source or angle quota.

1. Start with the best primary or authoritative source for the claim. Check
   identity, date, scope, and whether it actually supports the conclusion.
2. Seek independent corroboration, alternatives, and counterevidence when
   uncertainty or the consequences of error warrant it. Repeated copies of one
   source do not add independent evidence. Expand into a domain investigation
   only when it changes the answer.
3. Resolve or expose consequential disagreements. Separate sourced facts from
   inference. Confidence is claim-specific: a narrow official specification can
   be decisive for that specification; a disputed causal claim needs more than
   an authoritative name or a count of citations.
4. Stop when the material question is answered within the available budget, or
   report the exact remaining gap. A current-state answer is not yet answered
   while a channel it depends on is unchecked or an in-scope lead is
   unresolved, unless that channel or lead cannot be checked or resolved within
   the budget and the gap is reported (below). Do not keep searching solely to
   fill a tier.

Quick work may need one strong source; broader work may need varied sources and
iterative follow-ups. Never call a mechanism proven merely because several
sources repeat it. Candidate mechanisms retain support, counterevidence, gaps,
and a concrete validation method; executed validation is needed for cause or
improvement claims.

Verify every public URL you found or recalled before presenting it, per
`url-verify.md`; omit unverified ones. A URL the user gave, a local one or a
localhost address may be shown unfetched with its origin label; shown
unfetched, it is never marked verified. Repository, authenticated, or offline
authoritative evidence may use a safe stable relative locator, opaque record ID,
or bibliographic citation. Never expose credentials, PII, private endpoints,
traversal, or absolute host paths. The one exception is a URL the user gave, a
local one or a localhost address, shown back with its label and with
credentials or tokens removed; shown unfetched, it is not evidence.
Conflict sources follow the same rules.

`source_research` stays direct-capable. Five-lens research is only for an explicit
request or a consequential contested decision that actually needs independent
perspectives, root synthesis, and a separate peer critique; see
`five-lens-briefing.md`. A comparison or a "deep" request alone is no trigger.

Return the answer with supporting citations, material conflicts, uncertainty,
and next steps only where needed. Omit empty headings and internal process fields.
Compatibility fixtures' numeric budgets and HIGH/MEDIUM/LOW count rules do not
define ordinary confidence assessment.

## Current-state claims

Some answers depend on what exists now: the newest or best current model,
version, release or product, or a current price, availability or status. Such
an answer also claims that nothing newer, better or changed exists. The sources
that happen to come up cannot show that on their own. A stable fact, such as a
protocol's default port, needs none of this.

- **Check the publishing channels first.** Before ranking articles or reviews,
  check where the current state is published: release notes, changelogs,
  announcements, and model or package registries; for a price, availability or
  status, the vendor's own pricing, product or status page. Compare their dates
  with today's date. Rankings and aggregator posts lag behind. Use them for
  context, never to decide what is newest or current.
- **Cover the field, not just the first candidate.** Check the channels of each
  candidate you are considering and of each lead (below). When the question
  spans vendors, also check a cross-vendor listing that can be filtered to the
  category and sorted by date, such as a model or package registry, where one
  exists. Report any channel left unchecked within the budget as a gap.
- **Do not answer from memory.** Training data stops at a cutoff, so a
  remembered "latest" is a lead to check, not an answer.
- **Follow every in-scope lead.** A mention of something newer or changed that
  fits the request is a lead, even a single line in one snippet. Check it at
  its channel before concluding, however many older sources agree with your
  current answer. If you cannot resolve it, report it as a gap.
- **Date the answer.** State it as of the date checked and name the channels
  checked, for example "As of 2026-12-07, the vendor's model hub lists …". A
  channel read only through an archive snapshot dates the claim by the
  snapshot's capture date instead of the date checked
  ([fetch-recovery.md](fetch-recovery.md)). Give the release date of any item
  you name as newest, as its channel states it, or say the channel gives none.
  Name any channel you could not check; that limits the claim.
