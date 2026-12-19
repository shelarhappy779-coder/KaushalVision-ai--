import io
import os
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app


def test_full_backend_suite():
    with TestClient(app) as client:
        # 1. Health check
        r = client.get("/api/health")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "ok"

        # 2. Roles & Auth Login
        r_roles = client.get("/api/auth/roles")
        assert r_roles.status_code == 200
        assert len(r_roles.json()) == 5

        r_login = client.post(
            "/api/auth/login",
            json={"email": "admin@kaushalvision.in", "password": "Kaushal@2026"},
        )
        assert r_login.status_code == 200, r_login.text
        admin_token = r_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # Student login for RBAC check
        r_stu = client.post(
            "/api/auth/login",
            json={"email": "student@kaushalvision.in", "password": "Kaushal@2026"},
        )
        assert r_stu.status_code == 200
        stu_headers = {"Authorization": f"Bearer {r_stu.json()['access_token']}"}

        # Verify RBAC blocks student from Admin Panel
        r_forbid = client.get("/api/tools/admin/overview", headers=stu_headers)
        assert r_forbid.status_code == 403

        # Verify Super Admin accesses Admin Panel
        r_admin = client.get("/api/tools/admin/overview", headers=admin_headers)
        assert r_admin.status_code == 200
        assert len(r_admin.json()["data_sources"]) == 5

        # 3. Executive Dashboard
        r_dash = client.get("/api/dashboard/overview?state=Gujarat", headers=admin_headers)
        assert r_dash.status_code == 200
        assert r_dash.json()["kpis"]["predicted_job_demand"] > 0

        # 4. NLP Skill Extraction (exact prompt test case)
        r_nlp = client.post(
            "/api/intelligence/nlp/extract",
            json={
                "text": "We require a solar technician with panel installation, electrical wiring, maintenance and electrical safety knowledge."
            },
        )
        assert r_nlp.status_code == 200
        tech_names = [s["name"] for s in r_nlp.json()["technical_skills"]]
        assert "Solar Installation" in tech_names
        assert "Electrical Wiring" in tech_names
        assert "Maintenance" in tech_names
        assert "Electrical Safety" in tech_names

        # 5. Forecasting (LR, RF, XGBoost, ARIMA)
        r_fc = client.post(
            "/api/intelligence/forecast",
            json={
                "state": "Gujarat",
                "district": "Ahmedabad",
                "industry": "Renewable Energy",
                "skill_name": "Solar Installation",
                "horizon_years": 3,
            },
            headers=admin_headers,
        )
        assert r_fc.status_code == 200, r_fc.text
        fc_data = r_fc.json()
        model_names = {m["model_name"] for m in fc_data["model_comparison"]}
        assert model_names == {"Linear Regression", "Random Forest", "XGBoost", "ARIMA"}
        assert len(fc_data["forecast_series"]) == 36

        # 6. Skill Gap Analysis & Calculator
        r_gap = client.get("/api/intelligence/skill-gap?state=Gujarat")
        assert r_gap.status_code == 200
        assert r_gap.json()["summary"]["net_skill_gap"] > 0

        r_calc = client.post(
            "/api/intelligence/skill-gap/calculate",
            json={"predicted_demand": 5000, "estimated_supply": 2000},
        )
        assert r_calc.status_code == 200
        assert r_calc.json()["skill_gap"] == 3000
        assert r_calc.json()["classification"] == "Skill Shortage"

        # 7. India Map (Gujarat Featured)
        r_map = client.get("/api/intelligence/map")
        assert r_map.status_code == 200
        featured_districts = {d["district"] for d in r_map.json()["districts"] if d["is_featured"]}
        assert {"Ahmedabad", "Surat", "Vadodara", "Rajkot"}.issubset(featured_districts)

        # 8. Alerts, Training Recommendations & Capacity Optimizer
        assert client.get("/api/intelligence/alerts").status_code == 200
        assert client.get("/api/intelligence/explainable-ai").status_code == 200
        assert client.get("/api/training/recommendations?state=Gujarat").status_code == 200
        assert client.get("/api/training/capacity-optimizer").status_code == 200

        # 9. CSV Upload & Duplicate Detection (unique timestamped job so test is idempotent)
        import time
        uniq = int(time.time() * 1000)
        csv_content = (
            "job_title,company,industry,state,district,min_salary,max_salary,experience,qualification,description,openings\n"
            f"Test Rooftop Solar Lead {uniq},Helios Gujarat,Renewable Energy,Gujarat,Ahmedabad,25000,45000,2,ITI Electrical,Solar panel installation and electrical wiring lead,12\n"
        )
        r_up = client.post(
            "/api/jobs/upload",
            files={"file": ("test_jobs.csv", csv_content.encode("utf-8"), "text/csv")},
            headers=admin_headers,
        )
        assert r_up.status_code == 200, r_up.text
        assert r_up.json()["inserted"] == 1

        # Re-upload same CSV -> duplicate skipped
        r_dup = client.post(
            "/api/jobs/upload",
            files={"file": ("test_jobs.csv", csv_content.encode("utf-8"), "text/csv")},
            headers=admin_headers,
        )
        assert r_dup.status_code == 200
        assert r_dup.json()["duplicates_skipped"] == 1

        # 9b. Excel (.xlsx) Upload
        import pandas as pd
        df_xl = pd.DataFrame([{
            "job_title": "Excel Solar Grid Analyst",
            "company": "Gujarat Power Corp",
            "industry": "Renewable Energy",
            "state": "Gujarat",
            "district": "Surat",
            "min_salary": 28000,
            "max_salary": 46000,
            "experience": 2,
            "qualification": "Diploma Electrical",
            "description": "Solar panel installation, electrical safety, and preventive maintenance.",
            "openings": 8,
        }])
        xl_buf = io.BytesIO()
        df_xl.to_excel(xl_buf, index=False)
        xl_buf.seek(0)
        r_xl = client.post(
            "/api/jobs/upload",
            files={"file": ("test_jobs.xlsx", xl_buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            headers=admin_headers,
        )
        assert r_xl.status_code == 200, r_xl.text
        assert r_xl.json()["inserted"] == 1 or r_xl.json()["duplicates_skipped"] == 1

        # 10. OCR Certificate Test (synthetic PNG image)
        img = Image.new("RGB", (900, 360), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)
        draw.text((40, 40), "NATIONAL SKILL DEVELOPMENT CERTIFICATE", fill=(0, 0, 0))
        draw.text((40, 95), "Awarded to: Aarav Patel", fill=(0, 0, 0))
        draw.text((40, 145), "Institution: Government ITI Ahmedabad", fill=(0, 0, 0))
        draw.text((40, 195), "Course: Solar Installation and Electrical Safety", fill=(0, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        r_ocr = client.post(
            "/api/tools/ocr/upload",
            files={"file": ("sample_cert.png", buf.getvalue(), "image/png")},
            headers=admin_headers,
        )
        assert r_ocr.status_code == 200, r_ocr.text
        assert r_ocr.json()["verification_status"] == "pending_human_review"

        # 11. Kaushal AI Assistant (EN, HI, GU)
        for lang, msg in [
            ("en", "Which skills are growing in Ahmedabad?"),
            ("hi", "गुजरात में कौन से कौशल की मांग है?"),
            ("gu", "અમદાવાદમાં કયા કૌશલ્યોની માંગ વધી રહી છે?"),
        ]:
            r_chat = client.post("/api/tools/assistant/chat", json={"message": msg, "language": lang})
            assert r_chat.status_code == 200, r_chat.text
            assert len(r_chat.json()["reply"]) > 20

        # 12. PDF & CSV Report Downloads
        r_pdf = client.get("/api/tools/reports/download?report_type=skill_gap&fmt=pdf&state=Gujarat")
        assert r_pdf.status_code == 200
        assert r_pdf.content.startswith(b"%PDF")

        r_csv = client.get("/api/tools/reports/download?report_type=labour_market&fmt=csv&state=All")
        assert r_csv.status_code == 200
        assert b"KAUSHALVISION AI" in r_csv.content

    print("ALL 12 BACKEND VERIFICATION CHECKS PASSED!")


if __name__ == "__main__":
    test_full_backend_suite()
