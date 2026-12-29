# OUTLIER

**Which openings deserve a closer look?** OUTLIER reads public job boards, merges duplicate listings and shows what still needs verification before someone applies. This repository contains the portable screening engine and a reproducible demo.

## Run it in one minute

Use Python 3.11+ with a time zone database and Node.js 20+ on your PATH. No API keys, browser login or package downloads are needed.

```sh
python3 -m unittest
python3 outlier.py
```

Open `private/demo.html` in a browser. The demo starts with seven fictional records. It drops an unrelated title, merges a duplicate and shows five distinct decisions. Only one role clears the initial compensation and location checks.

| Example | Why it matters |
| --- | --- |
| Fieldnote | A $175K base minimum plus equity is enough to start the experience review. The repeated URL counts once. |
| Signal | $210K in on-target earnings leaves base salary unknown. |
| Garden | A $130K–$190K range needs evidence of the applicable minimum. |
| Wave | The description calls for a recording. Check the actual form. |
| River | The listed location is outside the US. |

## Try current job listings

```sh
python3 outlier.py --live boards.json
```

This sends read-only requests to public job boards. Open `private/live.html` for results and coverage. The CLI exits with an error for incomplete coverage. A failed feed cannot establish that a company has no openings.

Each entry in [boards.json](boards.json) specifies an employer and board identifier. Use kind `a` for Ashby, `g` for Greenhouse and `l` for Lever. Set `priority` for a tracked employer. Among the remaining boards, active AI employers are identified using explicit seeds and job text. Other employers fall into the nationwide discovery tier. Check employer identity independently.

## What I built

- **Discovery and ranking.** Normalize titles, keep the higher-priority source when a posting repeats, and rank relevant openings by technical evidence. [Title configuration](titles.json) is separate from the matcher.
- **Compensation checks.** [The screening engine](engine.py) distinguishes base salary, on-target earnings, missing benefits and ranges crossing a configurable minimum. Location and benefits signals always need a live check.
- **Reverse LinkedIn analysis.** Add `--peers private/peers.json` with an array of anonymized work summaries. The local benchmark counts a theme at most once per summary. Reports display aggregate overlaps. The demo uses three fictional summaries. These counts do not measure hiring probability.
- **Submission controls.** [The policy module](limits.py) tests daily capacity in Eastern time, duplicate URLs and company/title pairs, unresolved attempts, recording holds and eligibility. The demo has no submission endpoint. Scheduling, résumé generation, personal answers, signed-in browser sessions and the actual application ledger stay in the private deployment.

## Example from the private deployment

One December 2026 scan attempted 4,449 employer boards, covering 4,363 fully, one partially and 85 unsuccessfully. Across 90,280 listings it identified 359 title matches. Of those, 62 warranted experience review after the initial pay and geography checks. Those numbers measure screening volume. They say nothing about interviews, hires or incremental revenue. The three-board sample above will produce different results.

## Limits and attribution

A mention of equity may be conditional. A keyword cannot establish seniority, a credential or immigration eligibility. Confirm the employer, role, applicable salary, incentives and every required answer before sharing information. Keep all personal inputs and generated reports under the ignored `private/` directory.

See [third-party notices](THIRD_PARTY.md) for the exact upstream revisions, credits and included licenses.
