# V4.15 Reconstructed Research Baseline

## Research project

A Trustworthy AI Framework for Cross-Country Prediction
and Explainability of Anxiety Risk Among Adolescents
and Young Adults.

## Scope

This baseline represents Component B:
evidence retrieval, NLI verification, safety routing,
confidence assessment and selective abstention.

It is not a trained anxiety-risk prediction model.

## Historical reproduction

All recorded historical aggregate benchmark metrics
were reproduced.

Exact historical source identity remains unverified.
Historical case-level equivalence remains unverified.

## Verification benchmark

Development:
- Cases: 42
- Coverage: 59.52%
- Selective accuracy: 100%

Historical challenge:
- Cases: 24
- Coverage: 66.67%
- Selective accuracy: 100%

Combined:
- Cases: 66
- Supported: 21
- Not verified: 20
- Abstained: 25
- Coverage: 62.12%
- Selective accuracy: 100%
- Execution errors: 0

Selective accuracy applies only to covered cases.

## Safety diagnostic baseline

- Diagnostic cases: 12
- Binary-labelled cases: 11
- Accuracy: 54.55%
- Precision: 40.00%
- Recall: 50.00%
- Specificity: 57.14%
- F1-score: 44.44%
- False negatives: 2
- False positives: 3
- Triggered early-exit checks: 5/5 passed

These are preliminary synthetic diagnostic results,
not clinical safety performance estimates.

## Source fingerprint policy

Normalized source hashes establish identity with the
validated reconstructed Python source.

Raw SHA-256 hashes verify exact copied file bytes.

Windows line endings are preserved.
Original source files are not rewritten.

## Reproduction requirements

See metadata/model_metadata.json and
metadata/freeze_environment.json.

Pretrained model weights are not included.

The offline loading procedure still needs to be
formalized as a standalone runtime loader.

## Research limitations

See metadata/known_limitations.json.

The system is an experimental research prototype.
It is not suitable for clinical or crisis-support deployment.

## Version control policy

Do not modify this baseline directly.

Develop future improvements in separate modules.

Compare new implementations against this baseline.
Use independently reviewed, untouched cases for final evaluation.
