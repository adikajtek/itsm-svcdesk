---
lab5_triage:
  image: ghcr.io/adikajtek/itsm-svcdesk@sha256:1f570fd36abc14a95c90d11d569455ffbdf4fda059da3c4772c6d81e509d9e6f           # the digest the image job printed on main, lower case (P-10)
  sarif_receipt: 465                                         # the issue number of the sarif receipt whose files are in bakeoff/sarif/ (P-10)
---
<!-- ai-generated: 80% - ChatGPT helped structure the triage from the CI findings; I reviewed the evidence and decisions -->
# Triage

What the gates and the reporting scanners found on my service, and what I did about each (CI-SPEC.md P-11, P-12).
One row per rule of one tool; a row may cover several locations, and the Reason says which. Tool is the tool id of
P-15 (`trivy`, `grype`, `osv-scanner`, `gitleaks`, `semgrep`). Decision is one of `fix`, `ignore`,
`false-positive`, `accept`.

| Tool | Rule | Decision | Reason |
|---|---|---|---|
| trivy | CVE-TODO | fix | TODO: which package, which version fixed it, where you changed it (Dockerfile, pin) |
| trivy | CVE-TODO | ignore | TODO: the same reason as above the entry in .trivyignore, and until when |
| semgrep | TODO.rule.id | false-positive | TODO: why the rule is wrong about this code, with the file and line |

## Bake-off

The receipted canary set contains eight labelled defects and the five scanners showed materially different trade-offs. Trivy produced the strongest overall result: 4 true positives, 1 false positive and 4 false negatives, giving precision 0.8000, recall 0.5000 and F1 0.6154. It therefore detected half of the planted defects while keeping its false-positive count low. Gitleaks found all three planted secret defects, but also produced one unmatched finding; across the complete eight-defect set this gives 3 TP, 1 FP, 5 FN, precision 0.7500, recall 0.3750 and F1 0.5000.

Semgrep found three defects but also had three false positives, so its precision was 0.5000, recall 0.3750 and F1 0.4286. Grype and OSV-Scanner behaved identically on this set: each found the two vulnerable-dependency defects with no false positives, giving perfect precision of 1.0000, but recall of only 0.2500 and F1 of 0.4000 because they do not target the other defect classes. The comparison shows why scanner precision alone is not sufficient: Grype and OSV had no false positives but missed six of the eight defects. Conversely, Trivy had a small precision cost from one false positive but achieved the best recall and F1. The five tools are therefore complementary rather than interchangeable, and the CI gates combine focused detectors instead of treating one scanner as complete coverage.
