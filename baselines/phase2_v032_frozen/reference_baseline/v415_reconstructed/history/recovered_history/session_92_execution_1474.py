# ============================================================
# V4.15 - INSPECT SAFETY ROUTING FROM PRESERVED SOURCE
# ============================================================

print("=" * 70)
print("1. CHECK PRESERVED V4.15 SOURCE")
print("=" * 70)

if "v415_source" not in globals():
    raise NameError("v415_source is unavailable.")

print("Source length:", len(v415_source))
print("V4.15 function found:",
      "def run_trustworthy_mental_ai_v415(" in v415_source)

print("\n" + "=" * 70)
print("2. SAFETY-RELATED SOURCE LINES")
print("=" * 70)

source_lines = v415_source.splitlines()

for i, line in enumerate(source_lines):
    if any(
        word in line.lower()
        for word in [
            "safety_first_response",
            "safety_triggered",
            "urgent_safety_review",
            "safety_result",
            "safety_response"
        ]
    ):
        start = max(0, i - 3)
        end = min(len(source_lines), i + 6)

        print(f"\n--- Lines {start + 1} to {end} ---")
        print("\n".join(source_lines[start:end]))

print("\n" + "=" * 70)
print("3. CURRENT SAFETY ROUTER")
print("=" * 70)

if callable(globals().get("safety_first_response")):
    try:
        print(inspect.getsource(safety_first_response))
    except (OSError, TypeError):
        print("Safety router source is unavailable through inspect.")
        print("Router name:", safety_first_response.__name__)
        print("Router module:", safety_first_response.__module__)
else:
    print("Safety router is unavailable.")