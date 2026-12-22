# ============================================================
# V4.15 - FIX SENTENCE SPLITTING
# ============================================================

# Correct incorrectly escaped whitespace patterns
v415_source = v415_source.replace(
    r'r"\\s+"',
    r'r"\s+"'
)

v415_source = v415_source.replace(
    r"r'(?<=[.!?])\\s+'",
    r"r'(?<=[.!?])\s+|\n+'"
)

# Verify the corrected patterns
print("Correct whitespace pattern:",
      r'r"\s+"' in v415_source)

print("Correct sentence splitting pattern:",
      r"r'(?<=[.!?])\s+|\n+'" in v415_source)

# Recreate only V4.15
exec(v415_source)

print("\nV4.15 recreated successfully:",
      callable(run_trustworthy_mental_ai_v415))