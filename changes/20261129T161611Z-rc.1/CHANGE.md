---
lab6_change:
  id: CHG-20261129T161611Z
  candidate: "itsmlab.local/lab6-candidate:3d2528ea3633"
  stable: "ghcr.io/swasik/svcdesk-v2-seeded:2.0.0"
  strategy: canary
  change_type: standard
  risk: low
  rollback_plan: "set Caddy weights to 100/0 in one admin call so the stable 2.0.0 build keeps serving while the candidate is removed from user traffic"
  started: 2026-11-29T16:16:11Z
  finished: 2026-11-29T16:16:52Z
  outcome: rolled-back
  reason: "canary request observations stopped progressing for at least 15 seconds at weight 10"
  actions:
    - {at: 2026-11-29T16:16:11Z, action: "confirm weights 100/0 before starting the candidate", autonomy: closed-loop}
    - {at: 2026-11-29T16:16:12Z, action: "start svcdesk-canary with the candidate at weight 0", autonomy: closed-loop}
    - {at: 2026-11-29T16:16:17Z, action: "read the canary target state from Prometheus", autonomy: read-only}
    - {at: 2026-11-29T16:16:17Z, action: "set weights 90/10 for canary step 1", autonomy: closed-loop}
    - {at: 2026-11-29T16:16:17Z, action: "capture Prometheus counter baselines for canary step 1", autonomy: read-only}
    - {at: 2026-11-29T16:16:22Z, action: "read canary SLIs from Prometheus at weight 10: requests=0, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:27Z, action: "read canary SLIs from Prometheus at weight 10: requests=10, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:32Z, action: "read canary SLIs from Prometheus at weight 10: requests=30, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:37Z, action: "read canary SLIs from Prometheus at weight 10: requests=40, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:42Z, action: "read canary SLIs from Prometheus at weight 10: requests=40, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:47Z, action: "read canary SLIs from Prometheus at weight 10: requests=40, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:52Z, action: "read canary SLIs from Prometheus at weight 10: requests=40, 5xx=0, slow=0", autonomy: read-only}
    - {at: 2026-11-29T16:16:52Z, action: "set weights 100/0 and roll back the candidate", autonomy: closed-loop}
---
# Change record

## Why this change type

This is a standard change because the release procedure is pre-authorised, repeatable and bounded by an unattended
measurement gate. The candidate starts at zero user traffic, then receives only the configured canary weights. The
same Prometheus SLIs and SLO-derived burn-rate thresholds are evaluated on every run, and any failed step restores
100/0 routing immediately. The practice runs provide evidence that this procedure is understood before it is used.
A candidate with an unfamiliar deployment mechanism, a changed gate or thresholds that have not been exercised would
instead be a normal change requiring assessment before execution.

## Risk and what bounds it

The user risk is limited to requests routed to a bad candidate while enough evidence is collected and while the gate
reacts. The first step is only 10 percent of 40 requests per second, the gate checks every five seconds, and it uses
the configured SLO burn thresholds rather than a single failure. Availability fails above a five percent bad share
and latency above a ten percent slow share, with minimum bad-count evidence to avoid mistaking the dependency floor
for a release fault. A stalled canary is rolled back when its observed search counter stops progressing, which covers
the hang case where no failed request is recorded in the histogram. The 170 second script deadline is a final
fail-closed bound.

## The actions and their autonomy

Starting the canary, changing Caddy weights, promotion and rollback are closed-loop actions because the script decides
and executes them from the pre-authorised plan without a person during the run. Reading counters and SLI values from
Prometheus is read-only because it changes no service state. No approve-then-act action is used: if a human approval
were required for this release, it would have to exist before the unattended run starts rather than being requested
from stdin.
