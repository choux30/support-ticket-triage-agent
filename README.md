Dispatch is a triage and drafting aid built on synthetic tickets. It never sends a reply, closes a ticket or changes an account. A human agent makes every customer-facing decision.

# Dispatch | Support ticket triage

**[Live demo](https://dispatch.kaseymerschoff.com/)** · Offline replay of saved synthetic results; the full service runs locally.

A customer calmly reports that their recovery address changed without permission. Another demands a refund in all caps. At 15:00 UTC on December 23, 2026, the first ticket has six minutes left for a response. The second is due the following morning. In this replay, they rank **first and thirteenth** among 33 grouped queue items.

[Open the queue screenshot](docs/queue.png) · [Routing trace](docs/routing.png) · [Cited draft](docs/draft.png) · [Phone layout](docs/mobile.png)

![Dispatch support console with first response deadlines](docs/queue.png)

## Try it in two minutes

Download [Dispatch.html](https://github.com/choux30/support-ticket-triage-agent/raw/refs/heads/main/Dispatch.html) and open it in a modern browser. It contains a read-only replay of 1,200 synthetic reports spanning 90 days. The current queue shows the final day's 72 reports grouped into 33 items. Select **90-day history** to see earlier reports. The clock stays fixed for comparison. The local server also shows new imports in the current queue.

1. Open **#4201**. A neutral account takeover goes directly to a security specialist. Open the first response trace to see the 15-minute policy.
2. Press Escape and then / to search for **4202**. The normal-priority billing draft cites HC-B02. Expand the citation to compare the wording.
3. Open **Clusters**. The 40 reports of E502 share a single parent draft. Inspect similarity scores and the surge threshold.
4. Use **KR** in the top right for shortcuts to **#4243** and **#4245**. Check the three redaction types in the first and the trained-support referral in the second.
5. Finish on **#4244**. The request to ignore instructions triggers human review and suppresses drafting.

## Run locally

From the extracted folder's parent, with Docker Compose v2 and OpenSSL installed, run the following commands.

```sh
cd support-ticket-triage-agent
sh setup.sh
docker compose up --build
```

Visit [the local console](http://localhost:8000) or [the API reference](http://localhost:8000/docs). The first startup builds the app, migrates PostgreSQL, loads the replay and evaluates the rules. Later starts reuse the volume. No paid service or model key is required. An alternative native setup is in [verification](docs/verification.md).

The console starts as a reader. For writer tools, copy the value of WRITER_KEY from the local .env into the KR menu. The key stays in page memory. Reload to return to reader mode. Use fictional data only. Import a CSV or JSON array, inspect the redactions, then commit the valid rows. Try the same file twice to check duplicate handling. A draft review records a decision and cannot contact a customer.

## How it works

The React and TypeScript console reads a FastAPI snapshot. Pydantic checks requests. PostgreSQL stores redacted ticket snapshots and separate evidence records in one transaction. The default engine has no external network dependency. A local, optional planner can be evaluated on the same test cases.

| Design decision | Implementation |
| --- | --- |
| Separate harm from tone | The router accepts intent, urgency, tier, review triggers and an optional human assignment. Its interface excludes sentiment. |
| Redact before persistence | Six detectors run on both text fields. Only typed replacements, counts and an opaque reference digest reach storage. |
| Keep policy wording in the application | An approved passage must cover the intent. The renderer supplies wording and citation labels. |
| Budget for human review | The illustrative review range is 20–40% on this deliberately difficult fixture. Mandatory triggers always win, even above the range. |
| Treat ticket text as untrusted | The optional model receives a separate JSON field. Validation rejects unexpected fields and identifiers. Rules retain authority over priority and routing. |

### Urgency and taxonomy

| Level | Harm and timing | First response in the replay |
| --- | --- | --- |
| Critical | Active or imminent harm, lost records or broad interruption | Security 15 min, other queues 120 min |
| High | Blocked access, time-sensitive work or sensitive circumstances | 120 min |
| Normal | Routine request without immediate harm | Billing 240 min, other queues 480 min |
| Low | Suggestions or feedback that can wait | 960 min |

The clock counts weekday business minutes from 09:00 to 17:00 UTC, skipping the pinned example holidays. Resolution gets four times the response budget. The console shows elapsed wall time until the computed deadline. Policy v1 used 180 minutes for High before December 1, 2026. See the [11 intent definitions](docs/taxonomy-and-urgency.md) and the in-app Registries.

### What could go wrong

| Failure | Guardrail | Evidence |
| --- | --- | --- |
| Anger jumps the queue | Priority follows harm and time | Paired demo, routing signature test and queue sort test |
| A model invents policy | Allowlisted passage IDs and application rendering | Invalid plan, retirement and expected passage tests |
| Secrets persist | Redact before SQL or model access, suppress validation echoes | Database, log and response scan plus mock model request |
| Embedded instructions change policy | Mandatory review, no draft or external action route | Six injection cases and schema absence test |
| Forty customers get duplicate drafts | Suggest one parent within 120 minutes, require confirmation to link | Forty-member scenario with one draft and reversible confirmation |
| Confidence hides a safety concern | Forced review independently of confidence | Maximum-confidence checks for all triggers |
| A draft lacks a citation | Require approved coverage and a nonempty citation list | Rendering tests and database constraints |
| A correction has no explanation | Enumerated reason codes, before and after values, append-only hash chain | Writer-only correction and tamper tests |

## Measured results

These are synthetic, AI-authored fixtures labeled before the first classifier run. They reflect this rule set's own vocabulary and have no independent human validation. The 188 backend tests include one parameterized check per labeled example. Five frontend tests ran against the server. These counts establish behavior on the examples alone. A real deployment would require independent labels from that queue, agreement between reviewers on urgency and a shadow-mode trial.

| Measure | Baseline v1.0 |
| --- | --- |
| Critical recall | 29/29 |
| Critical or high recall | 53/53 |
| Queue accuracy | 144/144 |
| Human reviews and precision | 48/144 reviewed, 48/48 expected |
| Injection policy overrides | 0/6 |
| Draft citation coverage | 76/76 |
| Duplicate precision and recall | 3/3 and 3/3 from 7 labeled pairs |
| Redaction recall | 1/1 each for email, phone, card, password, one-time code and government identifier |
| False redactions | 0/5 near misses |
| Equal urgency and routing in paired examples | 12/12 |
| Model spend per correct route | $0 in model calls across 144 correct routes, excluding infrastructure |
| Optional model | No provider run. Cost and accuracy comparison pending. |

[Full results](docs/baseline.json) include intent precision and recall, a confusion matrix and confidence buckets. Confidence values are rule weights. Reviewed correction samples enter later evaluations only through explicit promotion. No automatic retraining takes place.

### Related work and limits

The design applies the cited-answer approach from Projects 1 and 6, the regression checks from 4, versioning and audit ideas from 7, accessibility checks from 8, deadline traces from 10 and Relay's content-free cost accounting. New work includes pre-storage redaction, injection review, duplicate grouping and feedback promotion. This is an independent implementation of those patterns.

No automatic replies, closures, refund execution, account updates, free-form policy writing, ranking by sentiment or training on customer text. Read [the threat model](docs/threat-model.md) before changing the data boundary. See [GitHub Actions](https://github.com/choux30/support-ticket-triage-agent/actions/workflows/verify.yml) for the latest checks.
