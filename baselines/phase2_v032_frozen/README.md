# Trustworthy-MentalAI — Phase 2 Frozen Snapshot

## Research project

A Trustworthy AI Framework for Cross-Country Prediction
and Explainability of Anxiety Risk Among Adolescents
and Young Adults.

## Snapshot versions

- Freeze: phase2-v0.3.2
- Integrated pipeline: 0.3.2-integration
- Contextual safety router: 0.2.5-context
- Reference verifier: V4.15-reconstructed

## Purpose

This snapshot preserves the Phase 2 modular safety and
evidence-verification integration before Phase 3 changes.

It is a versioned research prototype, not a clinically
validated or deployment-ready system.

## Preserved contents

- Modular Python implementation
- Research configuration files
- Synthetic development benchmark
- Annotation and evaluation protocols
- Phase 2 evaluation history
- Final comparative evaluation
- Seven research figures in PNG and PDF formats
- Original reconstructed V4.15 reference baseline
- Environment and dependency information
- Model identifiers and pinned revisions
- Research limitations and annotation review inventory
- SHA-256 integrity manifest

## Evaluation results

- Development cases: 120
- Development annotation agreement: 99/120 (82.50%)
- Previous regression agreement: 124/127
- Integrated technical regression: 247/247
- Unique normalized messages: 241
- Structural invariant checks: 3952/3952
- Legacy gate agreement: 31.67%
- Final development gate agreement: 100%
- Final macro F1: 0.8107
- Third-person recall: 35%
- Blocked-route verifier, embedding and NLI calls: zero

These are development and regression results, not
independent estimates of real-world clinical performance.

## Reproduction

Use the recorded Python environment and dependencies in
metadata/environment.json and
metadata/requirements-recorded.txt.

The recorded dependency list is not a complete
platform-independent dependency lockfile.

Run the fixture smoke test from the snapshot directory:

    python smoke_test.py

This checks version compatibility and routing behavior
without loading the actual embedding and NLI models.

Run the integrity verification script:

    python verify_integrity.py

The exact embedding and NLI model revisions are recorded
in metadata/model_metadata.json.

Model weights are not included. Real-model reproduction
requires the corresponding local model cache.

Historical evaluation scripts and reports may contain
original absolute project paths. These paths must be
adapted when reproducing the full historical experiments
in another environment.

The freeze verifies copied files and fixture execution.
It does not rerun the complete 247-record real regression.

## Remaining limitations

- All development annotations remain provisional.
- Independent annotation and adjudication are pending.
- Independent held-out evaluation is pending.
- Twenty-one development mismatches remain.
- Three previous regression mismatches remain.
- Two disputed concern bypasses remain.
- Third-person attribution requires further assessment.
- The 247 records are not independent observations.
- Multilingual and cross-cultural robustness is unverified.
- Participant-level anxiety data have not been integrated.
- Clinical validation has not been performed.

See documentation/known_limitations.json for the
complete documented limitations.

## Snapshot policy

Do not modify the frozen implementation.

Future research changes should be made in the active
project source directory or a new versioned snapshot.

The integrity manifest detects file changes when verified.
The snapshot is not protected by operating-system
write restrictions or an external digital signature.
