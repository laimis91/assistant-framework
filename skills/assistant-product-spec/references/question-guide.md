# Question guide

Topics a product spec usually needs, in the order that tends to matter most.
Ask only what is material and not discoverable (SKILL.md section 4). Each
example shows the plain-language wording, why it matters, and a default to
offer. Defaults you apply without an answer are `[Guess]`.

## Every product

| Topic | Ask, in plain words | Why it matters | Offer as default |
|---|---|---|---|
| Users | "Who will use this most? Anyone else who has to deal with it?" | Requirements differ by user; missing a secondary user (admin, installer) hides whole features. | The person themself as the first user. |
| Problem | "What goes wrong today without it? How do you cope now?" | The workaround is the bar the product must beat; no problem means no way to judge the solution. | None: leave open if unknown. |
| Success | "A month after launch, what would tell you it worked?" | Turns into the goals table and keeps scope honest. | One usage or outcome measure tied to the problem. |
| Appetite | "How much time or money do you want to spend on a first version?" | Fixes scope before detail; a small appetite means a smaller first version, not a rushed one. | A first version that tests the riskiest assumption. |
| Must-haves | "If it could only do one thing, what would it be?" | Separates Must from Should and Could. | The action that solves the stated problem. |
| Out of scope | "What should it definitely not do in this version?" | Stops assumed scope. | Accounts, payments, multi-language, admin tools: out unless needed for a Must. |
| Failure | "What should happen when something goes wrong, like no internet or a mistake?" | Unwanted-behaviour requirements are what non-experts most often miss. | Fail safely, keep the user's data, tell them in plain words. |
| Data and privacy | "Will it store anything personal: names, emails, health, money, location?" | Brings in legal, security, and deletion requirements. | Store the least needed; let users delete their data. |
| Constraints | "Anything fixed already: deadline, budget, platform, tools you must use?" | Constraints override recommendations. | None. |

## Software and UI

- Platforms and devices: web, phone, desktop; which first. Default: the one
  the main user already uses most `[Guess]`.
- Sign-in: needed at all, and why. Default: none until a Must needs it.
- Accessibility: keyboard use, screen readers, contrast. Default: WCAG 2.2 AA
  for public products `[Guess]`.
- Volume and speed: how many users or items, and how fast is fast enough
  (turn into a number, for example "results within 2 seconds").
- Integrations: other systems it must read from or write to.
- Content and tone: who writes the text, which languages.
- Look and feel: existing brand or design system, references they like.

## Physical products, 3D objects, and hardware

- Use environment: indoor or outdoor, temperature, water, dust, drops.
- Size, weight, and mounting limits, with units.
- Power: mains, battery, USB; run time per charge.
- Materials and manufacturing: 3D printing, machining, injection moulding,
  hand assembly; quantity (one, ten, a thousand) changes everything.
- Interfaces: connectors, buttons, displays, sensors, wireless.
- Safety and certification: mains voltage, children, food contact, radio
  (CE, FCC, UKCA) as they apply where it will be sold.
- Unit cost target and who builds it.
- Service: can the user repair, recharge, or replace parts.

For a circuit board add: inputs and outputs with voltage and current, board
size limit, layer count or assembly constraints if known, and which parts must
be sourced from where. These stay requirements on behaviour and limits; the
schematic and layout belong to the technical design.

## When the person does not know

Say what you would choose and why in one sentence, mark it `[Guess]`, and
move on. Put the guess in the decision summary as an owed decision. A safe,
reversible default lets you keep drafting; it does not confirm the guess,
which stays marked until the person confirms it. Stop drafting a requirement
whose answer changes safety, legal exposure, or cost by a large factor until
the person answers.
