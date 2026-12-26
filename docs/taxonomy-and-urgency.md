# Classification policy v1.0

| Intent | Definition | Default queue |
| --- | --- | --- |
| Security concern | Suspected unauthorized access or suspicious activity. | Security |
| Data loss | Unexpected loss of saved records or files. | Technical |
| Outage | Service interruption affecting multiple users. | Technical |
| Feature request | A request for a new capability. | General |
| Account access | A sign-in or password recovery problem. | Access |
| Billing | A question about charges, invoices or payments, including duplicate payments. | Billing |
| Refund | A request for money back without evidence of duplicate billing. | Billing |
| Bug report | An existing feature behaves unexpectedly. | Technical |
| How-to | Instructions for using an existing feature. | General |
| Complaint | Feedback without a more specific request. | General |
| Other | Insufficient evidence to identify the request. | Human review |

## Harm and time

* **Critical**. Harm is happening now or is imminent.
* **High**. Work is blocked today or a sensitive situation needs timely attention.
* **Normal**. A request needs follow-up with no near-term risk.
* **Low**. Feedback or a suggestion can wait without material harm.

Sentiment guides wording only. Tiers affect liaison escalation only. Security and data loss require human specialists. Injection and uncertain language require review. Any score below 0.70 also triggers review. An uncovered feature suggestion can route to General without a draft.
