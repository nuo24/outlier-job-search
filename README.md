# OUTLIER

**Which openings deserve a closer look?** OUTLIER reads public job boards, merges duplicate listings and shows what still needs verification before someone applies. Open this folder in Codex to search public boards, review matches and track direct Ashby applications with a private local ledger.

## Start in Codex

Download the source, open the extracted project folder in Codex and ask it to follow [AGENTS.md](AGENTS.md). Try this first.

> Run the offline checks, then search the sample boards. Show me GTM, marketing and growth engineering roles first and forward-deployed positions second. Prioritize Ashby. Show me the evidence and gaps before sharing anything.

For your own search, copy boards.json into private/ and edit that copy. Ask Codex to tailor your résumé from your own verified examples. You can use the local tracker without a cloud account. A browser-capable assistant or a person operates the actual forms. Each user supplies their own personal details, permissions, storage and schedule.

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

This sends read-only requests to public job boards. Use `--minimum 80000` to change the annual USD base floor. The default is $150,000. Open `private/live.html` for results and coverage. The CLI exits with an error for incomplete coverage. A failed feed cannot establish that a company has no openings.

Each entry in [boards.json](boards.json) specifies an employer and board identifier. Use kind `a` for Ashby, `g` for Greenhouse and `l` for Lever. Set `priority` for a tracked employer. Among the remaining boards, active AI employers are identified using explicit seeds and job text. Other employers fall into the nationwide discovery tier. Check employer identity independently.

If every board fails, check the errors in the report. On macOS compare the Python interpreter in your shell with the one used by your scheduled search. Use a Python installation with a working certificate store and keep HTTPS verification enabled.

## Track a direct application

Run `python3 applications.py status` to inspect the local ledger. Read [the packet format](AGENTS.md) before reserving a submission. After a live check and authorization, record the verified packet, exact PDF and answers before clicking Submit. Count success only after a receipt. Unresolved attempts reserve capacity on the original Eastern date. The default limit is one and the maximum is 50. Use a consistent limit across runs. The ledger is local to this installation.

Use `python3 applications.py export URL` to recover an application for interview prep. Replace URL with the direct Ashby job link. The private folder holds plaintext personal data and must stay out of version control.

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
