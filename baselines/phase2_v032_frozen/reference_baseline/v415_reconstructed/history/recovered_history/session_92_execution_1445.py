# ============================================================
# V4.15 - FIX REGEX ESCAPING
# ============================================================

v415_source = v415_source.replace(
    r'r"\\s+"',
    r'r"\s+"'
)

v415_source = v415_source.replace(
    r'r"(?<=[.!?])\\s+"',
    r'r"(?<=[.!?])\s+"'
)

start = v415_source.find("AGENT 2")
end = v415_source.find("if not evidence_items:", start)

print(v415_source[start:end])