# URL Verification Protocol

AI agents routinely hallucinate plausible-looking URLs. Every URL you found or recalled must pass the content check below before it is shown to the user.

## Rule
**Never present a URL you found or recalled without first verifying it resolves to relevant content.** A URL the user gave, one from a local source, or a localhost address may be shown without a fetch (see below); shown that way, it is labelled by where it came from and is never marked verified.

## Process

1. Open each URL in the research results and check its content. If a number or quote supports the recommendation, confirm it in the source's own text, not in a summary of the page. If you can't, say so next to it
2. If the URL fails (error status such as 404 or 403, timeout, block, paywall, login wall or interstitial):
   - when it supports a material claim, follow [fetch-recovery.md](fetch-recovery.md) and cite the recovered source, never the original URL, as verified; when recovery fails, drop it and report the gap;
   - otherwise drop it
3. Check the body, not the status: it must contain the expected title or claim-bearing text, and status code or body size alone never counts as success. An error page, rate-limit body, bot-check or CAPTCHA interstitial, redirect stub or login wall is a failed fetch even with HTTP 200: handle it under step 2. A real page on a different topic: drop it
4. If the URL resolves and content is relevant: keep it

## When to verify
Every URL you found or recalled, whatever its source:
- URLs from research agents
- URLs from search results (these are usually valid but still check)
- an official alternative or archive snapshot found under [fetch-recovery.md](fetch-recovery.md)
- URLs you construct from memory (e.g., "I think the docs are at...")
- URLs from cached/learned knowledge (they may have moved)

## Shown without a fetch
These may be shown without a fetch:
- URLs the user provided
- URLs from `git remote -v` or similar local sources
- localhost URLs during development

Label each by where it came from, with "not fetched" ("you provided; not fetched", "local; not fetched"), and never mark it verified. If the answer relies on what such a page says, read it with the process above like any other source; a page read that way and passing the content check may then be marked verified. If that read fails, handle it under step 2 like any other source, but keep the URL itself: it counts as not fetched, keeps its origin label, supports no claim, and the gap is reported. Remove any credentials or tokens before showing a URL (a `git remote -v` URL can carry them). A private, authenticated or other non-public URL, whoever supplied it, is never sent to a third-party archive, cache or render service.

In a structured result, a URL shown without a fetch is not evidence: it never goes in `verified_urls` or a typed source field, which keep their own rules.

## Output
Mark each URL in research output by how it was checked, and report a dropped URL as a gap without its link:
```
Sources:
- https://example.com/docs (verified)
- https://web.archive.org/web/20260806000000/https://example.com/pricing (verified; archive snapshot captured 2026-08-06; live page returned 403)
- https://wiki.example.com/team/runbook (you provided; not fetched)
- http://localhost:3000/health (local; not fetched)

Gaps:
- The example.com changelog page returned 404 and no official alternative or snapshot was found, so it was dropped.
```
