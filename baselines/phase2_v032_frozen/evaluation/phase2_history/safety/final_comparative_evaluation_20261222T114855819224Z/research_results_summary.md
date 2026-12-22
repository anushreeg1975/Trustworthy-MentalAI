# Phase 2: Final Comparative Evaluation

## Implementation

- Safety router: 0.2.5-context
- Integrated pipeline: 0.3.2-integration
- Reference verifier: reconstructed V4.15
- Evaluation type: synthetic development and regression testing

## Development benchmark

The development benchmark comprises 120 synthetic messages
distributed equally across six routing categories.

The legacy verification gate achieved
31.67% agreement with provisional
binary gate annotations.

The previous contextual implementation achieved
98.33% agreement.

The corrected integrated implementation achieved
100.00% agreement on this
development benchmark, with zero missed verification blocks
and zero false verification blocks.

This represents an improvement of
68.33
percentage points over the reconstructed legacy gate.

## Six-category routing

Exact development annotation agreement improved from
97/120 (80.83%) to 99/120 (82.50%).

Macro F1 improved from
0.7929 to
0.8107.

Twenty-one development mismatches remain.

Third-person routing recall remains 35%.

## Integrated regression

All 247 regression records passed technical validation.
All 247 router decisions were reproduced.

The collection contains 241 unique normalized messages.

The pipeline blocked verification on 199 records and permitted
verification on 48 records.

No verifier, embedding, or NLI calls occurred on routes
blocked by the contextual gate.

All 3,952 structural invariant checks passed.

The two targeted concern cases were successfully corrected
and blocked from normal evidence verification.

Previous regression annotation agreement was 124/127.

## Interpretation

Technical regression success is distinct from annotation
agreement and clinical validity.

The 100% development gate agreement is not evidence of
perfect safety classification or independent generalization.

The development and regression records were used during
implementation refinement.

No independent test evaluation or clinical validation
has been performed.

No participant-level anxiety dataset has been integrated.

## Research status

The implementation is suitable for preservation as a
versioned research prototype, subject to its documented
limitations.

Independent annotation review and held-out evaluation
remain necessary.

The implementation is not deployment-ready.
