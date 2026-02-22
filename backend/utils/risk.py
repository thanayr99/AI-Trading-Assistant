def confidence_from_probability(probability: float) -> str:
    if probability >= 0.8:
        return "High"
    if probability >= 0.6:
        return "Medium"
    return "Low"


def risk_from_probability(probability: float) -> str:
    delta = abs(probability - 0.5)
    if delta >= 0.3:
        return "Low"
    if delta >= 0.15:
        return "Moderate"
    return "High"
