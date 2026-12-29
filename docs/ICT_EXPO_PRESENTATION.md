# TestPilot – ICT Expo Presentation Outline (10 Slides)

---

## Slide 1: Title Slide
- **Title:** TestPilot – Web-Based Automated Software Testing and Reporting Platform
- **Bullets:**
  - BICT Undergraduate Software Engineering Project
  - Automated Python Project Validation, Sandboxed Pytest Execution & PDF Reporting
- **Visual:** TestPilot logo/header + Dashboard overview screenshot (captured from live local app).
- **Speaker Notes:** Introduce yourself, the project name, and its core goal: making automated code testing safe, structured, and easy to report.

## Slide 2: Problem Statement
- **Title:** Why Manual Student Code Testing Fails
- **Bullets:**
  - Running untrusted student `.zip` files directly on a host laptop risks hangs, fork bombs, and file damage.
  - Broken folder structures and syntax errors waste grading time.
  - No centralized execution history, trend analytics, or standardized PDF reports.
- **Visual:** Simple comparison graphic: "Manual Host Testing (Risky & Slow)" vs. "TestPilot (Isolated & Automated)".
- **Speaker Notes:** Explain the real university lab/assignment problem that motivated TestPilot.

## Slide 3: Motivation & Objectives
- **Title:** Project Objectives
- **Bullets:**
  - Multi-tenant authentication and strict project ownership.
  - Safe `.zip` ingestion defending against Zip Slip and ZIP bombs.
  - Non-executing static Python AST analysis.
  - Sandboxed Docker Pytest execution with resource/time limits.
  - Persistent execution history, analytics dashboard, and ReportLab PDF export.
- **Visual:** Numbered 5-step objective roadmap.
- **Speaker Notes:** Highlight that every objective maps to a real engineering and security requirement.

## Slide 4: Proposed Solution
- **Title:** Introducing TestPilot
- **Bullets:**
  - Upload `.zip` -> Validate Layout -> Analyze AST -> Run in Docker -> Inspect Results & Export PDF.
  - Zero-Trust rule: student code never executes on the host server.
- **Visual:** 5-stage pipeline flowchart.
- **Speaker Notes:** Walk through the user journey in 20 seconds.

## Slide 5: Main Features & Project Scope
- **Title:** Key Features & Supported Scope
- **Bullets:**
  - JWT Auth (`Argon2id`) + Project CRUD, Search, Filter, Sort, Archive & Delete.
  - Static AST test discovery and syntax diagnostics.
  - Structured results (`passed`, `failed`, `skipped`, `error`) + expandable tracebacks.
  - Scope: Python + Pytest (`src/` + `tests/`), academic prototype.
- **Visual:** Projects page & Execution Details screenshot.
- **Speaker Notes:** Be clear about what is in scope (Python/Pytest) and why scope discipline matters.

## Slide 6: System Architecture
- **Title:** Three-Tier System Architecture
- **Bullets:**
  - **Presentation:** React 18 + TypeScript + Vite + Tailwind CSS + Recharts.
  - **Application:** FastAPI + SQLAlchemy ORM + ReportLab + Docker SDK.
  - **Sandbox:** Hardened `python:3.11-slim-bookworm` container (`pytest==8.1.1`).
- **Visual:** Mermaid diagram from `docs/SYSTEM_ARCHITECTURE.md`.
- **Speaker Notes:** Explain how each tier communicates over REST/JSON, SQL, and the Docker Engine API.

## Slide 7: Technology Stack
- **Title:** Technology Choices
- **Bullets:**
  - **FastAPI:** Automatic OpenAPI docs (`/docs`), Pydantic validation, high performance.
  - **SQLite + SQLAlchemy:** Zero-config persistence with relational foreign-key cascades.
  - **React + TypeScript:** Modular reusable UI with compile-time type safety.
  - **Docker + Pytest + ReportLab:** Reproducible sandboxing, industry-standard Python testing, in-memory PDFs.
- **Visual:** Clean 4-column tech stack grid.
- **Speaker Notes:** Briefly justify *why* each tool fits a 21-day undergraduate project.

## Slide 8: Security & Docker Sandboxing
- **Title:** Defense-in-Depth Security
- **Bullets:**
  - **Upload:** 10 MB limit, `PK` magic bytes, Zip Slip `relative_to()`, symlink block, actual decompressed byte cap.
  - **Static Analysis:** `ast.parse()` only — no `exec()`, no `pip install`.
  - **Container:** `--network none`, `128 MB` RAM, `0.5` CPU, `64` PIDs, `10s` timeout, `UID 1000`, `--read-only`, `--cap-drop ALL`, `no-new-privileges`.
- **Visual:** 6-layer sandbox defense diagram (`docs/SECURITY.md`).
- **Speaker Notes:** Emphasize that security is layered; if one layer is tested, the next stops it.

## Slide 9: Testing Results & Demonstration
- **Title:** Quality Assurance & Verification Results
- **Bullets:**
  - **268 / 268** backend automated tests passed across 18 suites (`254` unit/API/mocked + `14` live non-mocked Docker tests; `0` failed, `0` skipped).
  - Frontend `tsc --noEmit` & `vite build` passed cleanly, plus manual browser walkthrough completed with no errors.
  - Live Docker verified on Docker Desktop `29.10.1` (WSL2): `demo-calculator` passing (`5/5`), failing (`4/5`), `10s` timeout, and PDF export.
- **Visual:** Test summary table + PDF report preview.
- **Speaker Notes:** Clearly distinguish mocked SDK error-branch tests from the 14 live non-mocked Docker tests and note that memory/PID ceilings were verified via live `HostConfig` inspection rather than active OOM/fork-bomb stress tests.

## Slide 10: Limitations, Future Work & Conclusion
- **Title:** Limitations, Future Enhancements & Conclusion
- **Bullets:**
  - **Limitations:** Python-only, no dynamic `pip install`, Docker Engine required for live runs, shared host kernel.
  - **Future Work:** Background job queue, offline wheel cache, multi-language runners, gVisor/Kata microVMs.
  - **Conclusion:** TestPilot delivers a verified, well-documented foundation for automated academic code testing.
- **Visual:** Roadmap / Thank You + Q&A prompt.
- **Speaker Notes:** Thank the panel and open the floor for questions.
