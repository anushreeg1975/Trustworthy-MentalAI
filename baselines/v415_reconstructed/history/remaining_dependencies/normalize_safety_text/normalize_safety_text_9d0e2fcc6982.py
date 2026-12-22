def normalize_safety_text(message):

    message = str(message).lower().strip()

    # Replace punctuation with spaces while preserving apostrophes
    message = re.sub(r"[^\w\s']", " ", message)

    # Normalize repeated whitespace
    message = re.sub(r"\s+", " ", message)

    return message.strip()