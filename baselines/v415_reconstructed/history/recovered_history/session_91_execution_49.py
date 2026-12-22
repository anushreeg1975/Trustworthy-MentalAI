# ============================================================
# FIX V4.15 FUNCTION DEFINITION
# ============================================================

v415_source = v415_source.replace(
    "def run_trustworthy_mental_ai_v48(",
    "def run_trustworthy_mental_ai_v415(",
    1
)

print(
    "Correct definition:",
    "def run_trustworthy_mental_ai_v415(" in v415_source
)

exec(v415_source)

print("\nV4.15 created:",
      callable(globals().get("run_trustworthy_mental_ai_v415")))

print("V4.7 preserved:",
      callable(run_trustworthy_mental_ai_v47))

print("V4.8 preserved:",
      callable(run_trustworthy_mental_ai_v48))

print("V4.14 preserved:",
      callable(run_trustworthy_mental_ai_v414))