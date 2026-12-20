# Methodology

## What goes in `rounds.csv`

A round is included when all of these hold:

- **London.** The company is headquartered in London, or the announcement or the company's own site names London as its main base. A London office alone is not enough.
- **AI-native.** AI is the core of the product, not a feature added to something else.
- **Announced and sourced.** There is a public announcement: a press release, the company or investor blog, or coverage in trade press. Every row links to one.
- **Any stage.** Pre-seed to growth. Debt or structured financing is included but labelled (`Debt` or `Growth`, with a note) so it can be filtered out.

Left out on purpose, as examples of how the rules apply:

| Company | Why it is not in the tracker |
|---|---|
| Hiverge | Headquartered in Cambridge, not London |
| Reflexivity | Headquartered in New York; London is one of its offices |
| Cenotian | Headquartered in Dublin |
| ORCA Computing | Quantum computing hardware; AI is an application, not the product |
| helloBill | UK base not confirmed as London, and the money was raised in early 2026 |

### Amounts

- `amount_usd_m` is the round size in **millions of US dollars**.
- When a round is announced in pounds or euros, use the dollar figure the source gives. If it gives none, convert at the exchange rate on the announcement date and say so in `notes`.
- `amount_as_reported` keeps the figure exactly as announced.
- `announced` is the date the round became public, not the date it closed.

## What goes in `roles.csv`

**Commercial roles** are customer- or revenue-facing jobs:

| Function | Examples |
|---|---|
| Sales | Account Executive, Founding Commercial Hire |
| Business development | BDR/SDR, Business Development, Capture and Bid |
| Partnerships | Partnerships, Corporate Development |
| Marketing | Product Marketing, Content, Head of Marketing |
| Growth & strategy | Founder's Associate, Growth, Deployment Strategist, BizOps |
| Customer & delivery | Customer Success, Account Management, Service Delivery |
| Solutions | Solutions Engineer/Scientist, Pre-sales |

Engineering, research, design, product management, legal, finance and people roles are left out.

Only roles based in London, or remote roles open to London, are tracked.

### Sources and freshness

- `source_type = official` means the role was seen on the company's own careers page or its applicant tracking system (Ashby, Workable, Greenhouse and similar).
- `source_type = aggregator` means it was seen only on a third-party job site. These are shown with a † and treated as unconfirmed.
- `first_seen` is the first week the tracker saw the role. `last_checked` is the last time someone confirmed it was still live.
- When a role disappears from the careers page, its `status` becomes `closed`. It stays in the file so time-to-fill can be measured later.

## Where rounds come from

Checked each week:

- [Tech.eu](https://tech.eu)
- [Sifted](https://sifted.eu)
- [UKTN](https://www.uktech.news)
- [EU-Startups](https://www.eu-startups.com) (UK section)
- [BusinessCloud](https://businesscloud.co.uk)
- [Dealroom news](https://dealroom.co/news)
- Investor announcement pages and LinkedIn

## Known limits

- Undisclosed rounds and rounds announced only to subscribers are missed.
- Careers pages change daily. A weekly check can miss roles that open and close within a week.
- "AI-native" is a judgement call. Borderline cases get a line in `notes`.
