def safety_first_response(message):
    result = _original_safety_router(message)

    result["safety_triggered"] = (
        result.get("status") != "CONTINUE_NORMAL_PIPELINE"
    )

    return result