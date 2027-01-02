def predict_waiting_time(
    hospital_id: str, emergency_type: str, priority: str
) -> dict[str, str | float]:
    """
    Temporary stub matching Handover 3 interface.
    Swap this body with the real trained ML model in Week 3-4 without touching main.py.
    """
    base_wait_by_hospital = {
        "H001": 12.5,
        "H002": 18.0,
        "H003": 9.5,
    }
    priority_adjustment = {
        "critical": -3.0,
        "high": -1.5,
        "medium": 0.0,
        "low": 4.0,
    }
    base = base_wait_by_hospital.get(hospital_id, 15.0)
    predicted = max(2.0, round(base + priority_adjustment.get(priority, 0.0), 1))
    return {
        "hospital_id": hospital_id,
        "predicted_waiting_time": predicted,
        "source": "mock_stub",
    }