"""Tests for KKH-41 Petition Upload & Status Tracking System."""

from pathlib import Path

from fastapi.testclient import TestClient

from petition_app import create_app


def test_petition_lifecycle_reallocation_search_and_dashboard(tmp_path: Path) -> None:
    app = create_app(db_url=f"sqlite:///{tmp_path / 'kkh41.db'}", upload_root=tmp_path / "uploads")
    client = TestClient(app)

    # Seeded dummy dashboard check (includes overdue PAD-2026-0001)
    dash = client.get("/api/dashboard").json()
    assert dash["total_petitions"] == 4
    assert dash["overdue_count"] >= 2

    # Upload new petition with dummy scanned file
    resp = client.post(
        "/api/petitions",
        data={
            "petitioner_name": "Kannan V",
            "village": "Marthandam",
            "category": "Water Supply",
            "subject": "Drinking water pipeline leak near ward 4",
            "phone": "9000000099",
            "sla_days": "5",
        },
        files={"scan": ("petition_scan.txt", b"Water pipeline leak petition text", "text/plain")},
    )
    assert resp.status_code == 200
    created = resp.json()
    pno = created["petition_number"]
    assert created["status"] == "received"
    assert len(created["scan_sha256"]) == 64

    # Allocate & re-allocate
    alloc = client.post(f"/api/petitions/{pno}/allocate", json={"official_name": "VAO Marthandam", "actor": "Sub-Collector"}).json()
    assert alloc["status"] == "allocated"
    realloc = client.post(f"/api/petitions/{pno}/allocate", json={"official_name": "RI Kuzhithurai", "actor": "Sub-Collector"}).json()
    assert realloc["assigned_official"] == "RI Kuzhithurai"

    # Mobile status progression
    upd = client.post(f"/api/petitions/{pno}/status", json={"status": "under_enquiry", "actor": "RI Kuzhithurai", "remarks": "Site visit scheduled"}).json()
    assert upd["status"] == "under_enquiry"

    # Search by village and verify complete audit history
    found = client.get("/api/petitions", params={"q": "Marthandam"}).json()
    assert any(item["petition_number"] == pno for item in found)

    detail = client.get(f"/api/petitions/{pno}").json()
    actions = [h["action"] for h in detail["history"]]
    assert actions == ["received", "allocated", "reallocated", "status_update"]
