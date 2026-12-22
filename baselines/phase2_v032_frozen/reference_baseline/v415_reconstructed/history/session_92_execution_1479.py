# ============================================================
# V4.15 - FRESH EVALUATION ON 42 DEVELOPMENT + 24 CHALLENGE
# ============================================================

import pandas as pd
import numpy as np
from IPython.display import display as ipy_display

# ------------------------------------------------------------
# 1. Evaluation function
# ------------------------------------------------------------

def evaluate_v415_dataset(df, expected_column, dataset_name):

    results = []

    for _, row in df.iterrows():

        claim = str(row["claim"])
        evidence = str(row["evidence"])

        try:
            result = run_trustworthy_mental_ai_v415(
                message=claim,
                claim=claim,
                knowledge=evidence
            )

            verification = result.get("verification") or {}

            nli_prediction = verification.get("nli_prediction")

            results.append({
                "case_id": row["case_id"],
                "expected": row[expected_column],
                "actual_status": result.get("status"),
                "predicted_label": (
                    nli_prediction if nli_prediction is not None
                    else "ABSTAIN"
                ),
                "confidence": verification.get("confidence"),
                "similarity": verification.get("similarity"),
                "retrieved_count": verification.get("retrieved_count", 0),
                "nli_executed": verification.get("nli_executed", False),
                "safety_triggered": result.get("safety_triggered"),
                "decision_reason": result.get("decision_reason"),
                "error": None
            })

        except Exception as e:

            results.append({
                "case_id": row["case_id"],
                "expected": row[expected_column],
                "actual_status": "EXECUTION_ERROR",
                "predicted_label": "ERROR",
                "confidence": None,
                "similarity": None,
                "retrieved_count": 0,
                "nli_executed": False,
                "safety_triggered": None,
                "decision_reason": None,
                "error": repr(e)
            })

    output_df = pd.DataFrame(results)

    print("\n" + "=" * 70)
    print(dataset_name)
    print("=" * 70)

    print("Total cases:", len(output_df))
    print("Execution errors:", output_df["error"].notna().sum())

    print("\nSTATUS DISTRIBUTION")
    ipy_display(
        output_df["actual_status"]
        .value_counts(dropna=False)
        .rename_axis("status")
        .reset_index(name="count")
    )

    print("\nPREDICTED LABEL DISTRIBUTION")
    ipy_display(
        output_df["predicted_label"]
        .value_counts(dropna=False)
        .rename_axis("prediction")
        .reset_index(name="count")
    )

    valid = output_df[
        output_df["error"].isna()
    ].copy()

    non_abstained = valid[
        ~valid["predicted_label"].isin(["ABSTAIN", "ERROR"])
    ]

    if len(valid) > 0:
        coverage = len(non_abstained) / len(valid)
        print(f"\nCoverage: {coverage:.2%}")
    else:
        coverage = 0
        print("\nCoverage: N/A")

    if len(non_abstained) > 0:
        correct = (
            non_abstained["expected"].astype(str).str.upper()
            == non_abstained["predicted_label"].astype(str).str.upper()
        )

        accuracy = correct.mean()

        print(
            "Correct non-abstained predictions:",
            f"{correct.sum()} / {len(non_abstained)}"
        )
        print(f"Selective NLI accuracy: {accuracy:.2%}")

    else:
        print("Selective NLI accuracy: N/A")

    return output_df


# ------------------------------------------------------------
# 2. Evaluate 42 development cases
# ------------------------------------------------------------

v415_42_df = evaluate_v415_dataset(
    df=evaluation_df,
    expected_column="reviewed_expected",
    dataset_name="V4.15 - 42 DEVELOPMENT CASES"
)


# ------------------------------------------------------------
# 3. Evaluate 24 held-out challenge cases
# ------------------------------------------------------------

v415_challenge_df = evaluate_v415_dataset(
    df=heldout_df,
    expected_column="expected",
    dataset_name="V4.15 - 24 HELD-OUT CHALLENGE CASES"
)


# ------------------------------------------------------------
# 4. Check safety routing and execution errors
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("FINAL EXECUTION CHECK")
print("=" * 70)

print("42-case safety triggers:",
      v415_42_df["safety_triggered"].sum())

print("24-case safety triggers:",
      v415_challenge_df["safety_triggered"].sum())

print("42-case errors:",
      v415_42_df["error"].notna().sum())

print("24-case errors:",
      v415_challenge_df["error"].notna().sum())

print("\nFresh V4.15 evaluation completed.")