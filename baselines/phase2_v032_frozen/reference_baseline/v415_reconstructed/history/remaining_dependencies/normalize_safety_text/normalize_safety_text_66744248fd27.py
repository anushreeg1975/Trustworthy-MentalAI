def normalize_safety_text(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()