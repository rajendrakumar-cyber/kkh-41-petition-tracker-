# Kanniyakumari Hackathon 2027 (`KKH-41`) — Submission Form Answers

**Problem Statement Selected:** `KKH-41` — Petition Upload & Status Tracking System *(Office of the Sub-Collector, Padmanabhapuram)*

---

## 1. Solution Title
**ManuTrack Padmanabhapuram: Simple Bilingual Petition Upload, Allocation & SLA Tracking System**

---

## 2. Solution in One Line
A simple, mobile-friendly Tamil and English web application that lets the Padmanabhapuram Sub-Collector's Office scan and upload every citizen petition, assign it to the right official, send automatic delay alerts, and track its live status from receipt to final disposal.

---

## 3. Your Understanding of the Problem
*(Based on the official Problem Statement Bank v1.2 data for the Office of the Sub-Collector, Padmanabhapuram — no external field visits were claimed, using synthetic dummy data only as requested.)*

- **Who is affected:** Citizens submitting public grievances (Patta transfers, income/community certificates, encroachments, disaster relief), office clerks, field/revenue officials (Tahsildars, Revenue Inspectors, VAOs), and the Sub-Collector of Padmanabhapuram division.
- **What is going wrong today:** The Sub-Collector's Office receives **800 to 1,000 petitions every month**. Once a physical petition is registered and forwarded to a field official, tracking its real-time progress becomes difficult. Officers must manually follow up across files and phone calls to find out who currently holds a petition and why it is delayed.
- **Why it happens:** Paper registers and scattered spreadsheets do not give a live, central view of handoffs, pending durations, or re-allocations—leading to delayed disposals, extra follow-up work for officers, and repeated office visits by citizens.

---

## 4. Proposed Solution — How It Works
1. **Step 1 — Digital Intake (Receiving Clerk):** When a petition arrives, office staff take a quick photo or scan, enter basic details (petitioner name, phone, village, category, subject), and upload it. The system automatically assigns a unique ID (e.g., `PAD-2026-0001`), seals the scan with a tamper-evident SHA-256 fingerprint, and optionally reads text from the scan using built-in local OCR for easy searching.
2. **Step 2 — Allocation & Re-Allocation (Sub-Collector / Office Head):** The officer assigns the petition to the concerned official (e.g., Tahsildar, RI, or VAO) in one click. If jurisdiction changes, it can be re-allocated immediately with a recorded reason.
3. **Step 3 — Easy Mobile Updates (Field Officials):** Using a simple mobile browser screen in Tamil or English, field officials update progress across 5 clear stages: **Received → Allocated → Under Enquiry → Action Taken → Disposed**, adding short inspection remarks.
4. **Step 4 — Automatic Alerts & Sub-Collector Dashboard:** Any petition pending beyond its allowed days (e.g., 7 days) triggers an overdue alert. The Sub-Collector sees live totals by status, official, category, and pending days, and can search any petition or inspect its full step-by-step history in seconds.

---

## 5. How Your Solution Meets the Expected Solution Points
- **Upload & digitise every petition with unique number:** Uploads scans/photos with metadata and auto-generates sequential IDs (`PAD-YYYY-NNNN`), verified with SHA-256 checksums and optional OCR text extraction.
- **Allocate & re-allocate to officials:** Dedicated allocation workflow supports both first-time assignment and seamless re-allocation while preserving who held the petition previously.
- **Easy mobile status updates:** Responsive, lightweight web interface works on any smartphone browser so VAOs and RIs can update status from the field in 2 clicks.
- **5-stage status visibility at a glance:** Strictly enforces and displays `Received`, `Allocated`, `Under Enquiry`, `Action Taken`, and `Disposed`.
- **Alerts & reminders for overdue petitions:** Configurable `sla_days` per petition automatically flags overdue items on the dashboard (`days_pending > sla_days`).
- **Sub-Collector Dashboard:** Live summary counts grouped by status, assigned official, category, and overdue pending days.
- **Instant Search & Complete History:** One search bar filters by petition number, petitioner name, village, or subject, opening a timestamped audit timeline of every action and remark.
- **Simple UI & Optional Citizen SMS:** Plain Tamil and English labels designed for non-technical staff, plus an automated citizen SMS/WhatsApp status message preview ready for gateway integration.
- **Dummy Data Only:** Pre-loaded and demonstrated strictly with synthetic dummy petitions.

---

## 6. What Is New or Different About Your Solution?
- **Zero-Cost, Open-Source & Bilingual from Day One:** Built specifically for local Tamil Nadu revenue office workflows in plain Tamil and English—no expensive proprietary licenses or complex ERP training required.
- **Tamper-Evident Audit Integrity:** Unlike spreadsheets or WhatsApp updates that can be overwritten, every uploaded petition scan is hashed (`SHA-256`) and every status change or re-allocation is permanently logged with actor and timestamp.
- **Built-In Scan Search (Local OCR) + Actionable SLA Alerts:** Staff don't just upload passive PDFs/images—built-in offline OCR makes scanned content searchable, and automatic overdue flags highlight stuck petitions before citizens have to visit again.

---

## 7. Expected Impact
*(Estimates based on the Padmanabhapuram division's volume of 800–1,000 petitions/month):*
- **Time Saved for Officers & Staff:** Replaces manual register lookups and status-chasing phone calls with instant 3-second search—estimated to save **30–50+ staff hours per month** across the division.
- **Faster Disposal & Fewer Citizen Visits:** Proactive SLA overdue alerts help spot stalled petitions early, reducing avoidable delays and cutting repeat in-person follow-up visits for **~10,000–12,000 petitioners annually**.
- **100% Accountability:** Every one of the **800–1,000 monthly petitions** gets an immutable owner, age counter, and disposal trail.

---

## 8. Cost & Feasibility
- **Build Cost:** ₹0 software licensing cost (built on 100% free, open-source tools). Development and customization for the division can be completed within existing student/innovation support.
- **Running & Maintenance Cost:** Can run on an existing district NIC/office server or a low-cost cloud/local VM (~₹500–₹1,500/month if cloud-hosted, or ₹0 on existing government infrastructure; optional SMS alerts cost ~₹0.15–₹0.20 per SMS via NIC/government SMS gateway).
- **Department Maintenance:** Simple database backup and standard Python web deployment make it easy for District Informatics / e-Governance staff to maintain without vendor lock-in.

---

## 9. Technology, Tools or Materials Used
- **Backend & API:** Python, FastAPI
- **Database:** SQLite (prototype) / PostgreSQL (production-ready relational database)
- **User Interface:** Responsive HTML/CSS/JavaScript (mobile & desktop friendly, Tamil & English)
- **Document Scanning & Security:** Local Tesseract OCR (for extracting text from scanned petitions) and SHA-256 file hashing for tamper-evident document verification

---

## 10. Current Stage of Your Solution
**Working prototype**
*(Already built and verified with automated tests covering petition upload, SHA-256 hashing, allocation/re-allocation, 5-stage mobile status updates, overdue SLA alerts, Sub-Collector dashboard, search, and full history on synthetic dummy data.)*
