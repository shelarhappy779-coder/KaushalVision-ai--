# KAUSHALVISION AI
### AI-Enabled Labour Market Intelligence & Skill Demand–Supply Forecasting Engine
**Tagline:** *Predict Skills. Empower Workforce. Shape India's Future.*

KaushalVision AI is a full-stack AI/ML workforce intelligence and decision-support platform designed for Government policy analysts, Training Institutes, Employers, and Job Seekers across India (featuring Gujarat: Ahmedabad, Surat, Vadodara, Rajkot, Gandhinagar).

---

## Key Modules Implemented

1. **Executive Intelligence Dashboard** — KPI cards, historical demand-supply trends, industry comparisons, state intelligence, district gaps, and emerging skills.
2. **Labour Market Data Management & Explorer** — CSV & Excel (`.xlsx`) upload with validation, field cleaning, SHA-256 duplicate detection, manual CRUD, and historical series tracking.
3. **NLP Automatic Skill Extraction** — `spaCy` PhraseMatcher + `scikit-learn` TF-IDF cosine similarity extracting Technical Skills, Soft Skills, Qualifications, Experience, Job Roles, Sectors, Related Skills, confidence scores, and manual verification.
4. **AI Future Job Demand Forecasting** — Trains and compares **Linear Regression**, **Random Forest**, **XGBoost**, and **ARIMA** (`statsmodels`) on historical time series for 1-Year, 3-Year, and 5-Year horizons with held-out **MAE**, **RMSE**, confidence intervals, and Explainable AI (XAI).
5. **Skill Gap Analysis Engine** — Computes `Skill Gap = Predicted Demand - Estimated Available Workforce` across states, districts, industries, roles, and skill categories.
6. **India Hyperlocal Intelligence Map (Leaflet)** — Interactive GIS map highlighting Gujarat (Ahmedabad, Surat, Vadodara, Rajkot) and pan-India clusters.
7. **Emerging Skill Early Warning System** — Automated radar for rapidly growing skills and critical shortages.
8. **Smart Training Recommendations & Capacity Optimizer** — Recommends NSQF courses to introduce/expand and calculates new training centres needed per district.
9. **Explainable AI (XAI) & Responsible AI** — Feature weights, limitations, bias checks, and strict separation of sample/simulated vs. verified data.
10. **Computer Vision & Certificate OCR** — `OpenCV` preprocessing + `RapidOCR` / `Tesseract` extraction with mandatory human-in-the-loop verification (never auto-certifies practical skills).
11. **KAUSHAL AI Assistant** — Multilingual chatbot (**English**, **Hindi**, **Gujarati**) grounded in live database analytics with local fallback when no LLM API key is set.
12. **PDF & CSV Report Generation** — Downloadable `ReportLab` PDFs (with embedded `Matplotlib` charts) and CSV exports for all 5 intelligence report types.
13. **5-Role RBAC & Admin Panel** — JWT + bcrypt auth across Super Admin, Government / Policy Analyst, Industry / Employer, Training Institute, and Student / Job Seeker.

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLAlchemy + AI/ML)
```powershell
cd backend
.\.venv\Scripts\activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Docs: `http://127.0.0.1:8000/docs`
- Default local DB: `sqlite:///./kaushalvision.db` (PostgreSQL supported via `DATABASE_URL` in `.env`).

### 2. Frontend (React + TypeScript + Tailwind + Recharts + Leaflet)
```powershell
cd frontend
npm install
npm run dev
```
- App URL: `http://127.0.0.1:5173`

---

## Demo Accounts (Password: `Kaushal@2026`)
| Role | Email |
| :--- | :--- |
| Super Admin | `admin@kaushalvision.in` |
| Government / Policy Analyst | `policy@kaushalvision.in` |
| Industry / Employer | `employer@kaushalvision.in` |
| Training Institute | `institute@kaushalvision.in` |
| Student / Job Seeker | `student@kaushalvision.in` |

---

## Data Provenance & Transparency
Data source connectors for **NCS**, **PLFS / MoSPI**, **e-Shram**, **Skill India Digital Hub (SIDH)**, and **National Qualifications Register (NQR)** are modeled in the `data_sources` registry with explicit licensing/API status. All built-in regional indicators and AI predictions are clearly labelled as **Sample / Demonstration** or **Simulated AI Prediction**.
