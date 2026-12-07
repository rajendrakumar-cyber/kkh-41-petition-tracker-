# ManuTrack Padmanabhapuram (`KKH-41` — Petition Upload & Status Tracking System)

Built for **Kanniyakumari Hackathon 2027** (*Office of the Sub-Collector, Padmanabhapuram — Revenue Administration & Smart Governance, Software & AI Track*).

## Key Features
- **Petition Upload & SHA-256 Sealing:** Digitize citizen petitions (scan/photo + metadata), generate unique IDs (`PAD-YYYY-NNNN`), compute SHA-256 checksums, and extract searchable text via optional local Tesseract OCR.
- **Allocation & Re-Allocation:** Assign petitions to Tahsildars, Revenue Inspectors, or VAOs and re-allocate cleanly with full transfer remarks.
- **Mobile-Friendly 5-Stage Tracking:** `received` → `allocated` → `under_enquiry` → `action_taken` → `disposed`.
- **SLA Delay Alerts & Sub-Collector Dashboard:** Configurable `sla_days`, automatic overdue detection, counts by status/official/category, instant search, and complete audit history.
- **Synthetic Demo Data Only:** Pre-seeded with dummy Padmanabhapuram petitions (`PAD-2026-0001` to `PAD-2026-0004`).

## Quick Start

```bash
pip install -r requirements.txt
uvicorn petition_app:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080` in your browser.

## Run Tests

```bash
pytest -v test_petition_app.py
```
