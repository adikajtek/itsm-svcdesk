---
lab6_blast_radius:
  postmortem_action: {bug: ITSM-45, commit: 3871a55ae9445631369478ca3cec2215e5333c1a}
---
<!-- ai-generated: 90% - ChatGPT drafted the reasoning from my measured Lab 6 practice runs; I reviewed the arithmetic, measurements and conclusions. -->

# Blast radius

## Gate

I use the course checkpoint as the Lab 3 baseline because it gives a release SLO that the stable build can satisfy and keeps the release gate independent of changes made after my accepted Lab 3 submission. The availability objective is 0.995, so its error budget is `1 - 0.995 = 0.005`. With `max_burn_rate: 10`, the availability gate is therefore `10 x 0.005 = 0.05`, or 5% failed canary searches. The latency objective is 0.99 within 0.3 s, so its budget is `1 - 0.99 = 0.01`; the corresponding gate is `10 x 0.01 = 0.10`, or 10% of canary searches slower than 0.3 s.

The stable 2.0.0 traffic showed only a small 5xx floor: the four practice evaluations reported stable floors between roughly 0.06% and 0.36%, far below the 5% availability threshold. The checkpoint profile can also have a non-zero latency floor, so the latency threshold is deliberately above ordinary noise rather than equal to the SLO budget itself. My gate additionally requires at least five 5xx observations or twelve slow observations before a bad share can cause rollback. This prevents a single dependency error, or a few slow searches, from rolling back an honest release.

At the first 10% step, the 40-search/s workload sends approximately `40 x 0.10 = 4` searches/s to the canary. A 45 s step should therefore produce about `4 x 45 = 180` canary searches. The honest practice run produced 170 searches by 45 s, and the configured `min_requests: 150` was reached before that step passed. At 50%, the expected rate is about 20 canary searches/s; the second step observed 340 searches after 21 s. The gate reads Prometheus every 5 s. More frequent reads would shorten detection latency but would also create more opportunities for random floor errors to look significant.

No data is not treated as healthy. A hung candidate eventually stops increasing its `/kb/search` counters, so error and latency ratios alone would misleadingly remain zero or empty. My gate therefore tracks progress of the canary request counter separately. If that counter does not increase for at least 15 seconds, the release fails closed and the weights are restored to 100/0. This is what detected the practice hang even though `/health` continued to report healthy.

## Blast radius

The course workload is `R = 40` searches/s. I compare the measured results with `failures ~= c + R x w x q x D`, where `c` is the evidence required before the gate may fail, `w` is the current canary weight, `q` is the bad share, and `D` is the reaction delay while the evidence becomes observable, Prometheus is scraped, the gate reads it and Caddy receives the rollback.

| run | behaviour | outcome | measured blast radius | c | w | q | D (s) | predicted |
|---|---|---|---:|---:|---:|---:|---:|---:|
| rc.1 | hang | rolled-back | 100 | 0 | 0.10 | 1.00 | 25 | `40 x 0.10 x 1.00 x 25 = 100` |
| rc.2 | honest | promoted | 0 | 0 | 0.10 -> 0.50 | ~0 excess | 66 | ~0 excess failures |
| rc.3 | slow | rolled-back | 25 | 12 | 0.10 | 0.324 | 10 | `12 + 40 x 0.10 x 0.324 x 10 = 25.0` |
| rc.4 | errors | rolled-back | 22 | 5 | 0.10 | 0.40 | 10 | `5 + 40 x 0.10 x 0.40 x 10 = 21` |

The hang is dominated by the `R x w x q x D` term because no completed failed request exists for the ratio gate to count. Once the candidate stopped answering, every search routed to it became user-visible blast radius until the lack of counter progress was observed and rollback completed. The measured 100 failures are consistent with about 25 seconds at 10% of 40 searches/s. This is also why increasing the first weight would be dangerous: at 20%, the same delay would predict about 200 failures, already beyond the course ceiling of 150.

For the slow candidate, the gate required twelve slow observations. The decisive sample contained 12 slow searches among 37 observed searches, or about 32.4%, against the 10% threshold. Slow failures take extra time to become visible because the request must first complete or time out, which explains the reaction component and the measured blast radius of 25. For the errors candidate the decisive sample contained 12 failures among 30 canary searches, or 40%, against the 5% threshold. The simple estimate gives 21 and the measured result was 22, close enough for a deliberately coarse blast-radius model.

The honest candidate measured a blast radius of zero. It did contain ordinary dependency noise, including one 5xx during the second step, but the runner subtracts the stable-build floor when calculating candidate-attributable 5xx. The gate therefore did not convert background failures into a release failure. Longer observation windows, a larger initial weight or a slower gate loop would all increase `D` or `w` and could push a bad release over the limit even if the same threshold eventually caused rollback.

## Change classification

I classify this release as a standard change. The procedure is repeatable and pre-authorised: the stable image, candidate slot, SLO-derived thresholds, traffic weights, rollback mechanism and timeout are known before execution. The script does not ask a person to interpret a graph during the release. Instead, the risk is bounded by the initial 10% weight, the measured Prometheus gate and an automatic rollback to 100/0. The four practice runs support that classification: the honest candidate was promoted, all three sabotaged candidates were rolled back, and every measured blast radius remained below 150.

Reading Prometheus is a read-only action because it observes release evidence without changing the service. Starting the candidate at zero user weight, changing the routing weights, promoting the candidate and restoring 100/0 are closed-loop actions: the automation both decides and acts under a policy that was authorised before the run. There is no interactive approve-then-act action because stdin is intentionally unavailable during grading and because waiting for a human after a bad threshold is crossed would increase blast radius.

In a production process I would want human approval before the run when the release procedure itself changes: for example, a new SLI, a materially different burn-rate threshold, a larger first weight, a new routing mechanism, or a rollback plan that has not been exercised. I would not place approval between detection and rollback. Once the pre-authorised safety condition fails, rollback should remain automatic; the person should review the evidence afterwards and decide whether a later release attempt is justified.

## Postmortem action

The declared Lab 4 checkpoint postmortem identified ITSM-45: write the “switch the last flags off first” step into the checkout runbook. The incident showed why rollback order matters: when several changes happen close together, changing unrelated components first increases recovery time and makes it harder to identify the change that actually caused the customer-visible degradation.

The commit referenced in this file adds `release/checkout-runbook.md`. Its recovery procedure explicitly tells the operator to disable the most recently changed feature flags first and to work backwards through flag changes while observing checkout symptoms and release telemetry. This implements the process action without weakening the automated Lab 6 release gate.

A normal run of `deploy.sh` still performs its own closed-loop rollback when availability, latency, or canary progress violates the release policy: Caddy is restored to 100% stable and 0% candidate. The runbook addresses the adjacent operator procedure for a flag-related incident. The Lab 6 practice runs demonstrate that the automated part already fails closed; the new runbook documents the ordering to use when feature flags are also part of the change. It does not automate flag mutation itself, so an operator must still identify the relevant flag changes and execute that part of recovery.

