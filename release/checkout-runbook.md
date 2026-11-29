<!-- ai-generated: 80% - ChatGPT drafted this Lab 6 release runbook from the checkpoint postmortem action ITSM-45; I reviewed the rollback order and wording. -->

# Checkout release runbook

## Rollback after a suspicious flag change

When checkout degrades immediately after one or more feature-flag changes, switch the most recently changed flags off first.

Use reverse change order: disable the last flag changed, observe the checkout symptoms and release telemetry, then continue backwards only if the service has not recovered. Do not start by changing unrelated infrastructure or older flags.

For the Lab 6 release process, rollback of the canary itself remains automatic: `deploy.sh` restores Caddy to 100% stable and 0% candidate when the SLO gate fails. This runbook step covers the operator action around feature flags that may have contributed to the release incident.

After recovery, record which flag change restored service and review whether the flag requires a safer rollout policy before it is enabled again.
