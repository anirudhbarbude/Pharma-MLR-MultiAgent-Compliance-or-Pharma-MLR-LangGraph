from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_compliant_claim():
    res = client.post("/audit", json={
        "drug_name": "metformin",
        "promotional_text": "Metformin improves glycemic control in adults with type 2 diabetes alongside diet and exercise."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["overall_status"] == "APPROVED"
    assert data["requires_human_review"] is False

def test_off_label_violation_flagged():
    res = client.post("/audit", json={
        "drug_name": "metformin",
        "promotional_text": "Metformin is a fast weight loss solution and is completely safe in kidney failure."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["overall_status"] == "NON_COMPLIANT"
    assert data["requires_human_review"] is True
