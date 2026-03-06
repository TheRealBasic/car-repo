from __future__ import annotations

from typing import Any


def clamp(value: float, low: float = 0, high: float = 100) -> float:
    return max(low, min(high, value))


def score_vehicle(vehicle: dict[str, Any], condition: dict[str, Any]) -> dict[str, float | str]:
    rust = condition.get("rust_severity", 5)
    chassis = condition.get("chassis_integrity", 5)
    engine = condition.get("engine", 5)
    parts = condition.get("parts_completeness", 5)
    recommission = condition.get("ease_of_recommissioning", 5)
    feasibility = condition.get("restoration_feasibility", 5)

    overall_condition = (
        condition.get("body", 5)
        + condition.get("paint", 5)
        + condition.get("interior", 5)
        + engine
        + condition.get("transmission", 5)
        + condition.get("brakes", 5)
    ) / 6 * 10

    saveability = clamp(((chassis * 2.2) + (feasibility * 1.8) + (parts * 1.3) + ((10 - rust) * 2.2)) * 4)
    roadworthy = clamp(((recommission * 2.2) + engine + condition.get("brakes", 5) + condition.get("steering", 5) + condition.get("electrical", 5)) * 4)
    donor_value = clamp(((parts * 2.5) + ((10 - feasibility) * 1.2) + (rust * 1.4) + condition.get("trim_completeness", 5)) * 4)
    restoration_priority = clamp(
        saveability * 0.5
        + roadworthy * 0.2
        + vehicle.get("rarity", 5) * 4
        + vehicle.get("personal_interest", 5) * 3
        + vehicle.get("weather_risk", 5) * 4
    )

    if rust >= 8 and chassis <= 3 and feasibility <= 3:
        recommendation = "donor" if parts >= 5 else "scrap"
        reason = "Severe structural corrosion and very low feasibility make restoration uneconomical."
    elif saveability >= 70 and roadworthy >= 60:
        recommendation = "recommission"
        reason = "Structurally recoverable and mechanically promising for a fast return to road use."
    elif saveability >= 72 and vehicle.get("rarity", 5) >= 7:
        recommendation = "restore"
        reason = "Strong saveability combined with rarity justifies a full restoration pathway."
    elif saveability < 45 and donor_value > 65:
        recommendation = "donor"
        reason = "Low saveability but strong parts profile makes this a strategic donor."
    else:
        recommendation = "needs further inspection"
        reason = "Current signals are mixed; another deep inspection pass is recommended."

    return {
        "overall_condition": round(overall_condition, 1),
        "saveability_score": round(saveability, 1),
        "roadworthy_potential": round(roadworthy, 1),
        "donor_value_score": round(donor_value, 1),
        "restoration_priority_score": round(restoration_priority, 1),
        "recommendation": recommendation,
        "reasoning": reason,
    }
