import json
import re
from typing import Any, Dict, List

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Alert, JobPosting, Location, Skill, TrainingCourse, WorkforceSupply

settings = get_settings()


def _detect_language(text: str, requested_lang: str) -> str:
    if requested_lang in ("en", "hi", "gu"):
        return requested_lang
    if re.search(r"[\u0A80-\u0AFF]", text):
        return "gu"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    lower = text.lower()
    if any(w in lower for w in ["gujarati", "શું", "કેવી", "કયા", "અમદાવાદ", "ગુજરાત"]):
        return "gu"
    if any(w in lower for w in ["hindi", "kya", "kaun", "kaise", "batao", "अहमदाबाद", "गुजरात"]):
        return "hi"
    return "en"


def _gather_platform_context(db: Session, query: str) -> Dict[str, Any]:
    q_low = query.lower()

    # Check if user mentions a specific district/state
    locations = db.query(Location).all()
    matched_loc = None
    for loc in locations:
        if loc.district.lower() in q_low:
            matched_loc = loc
            break
    matched_state = None
    if not matched_loc:
        for loc in locations:
            if loc.state.lower() in q_low:
                matched_state = loc.state
                break

    # Top skill gaps
    gap_q = db.query(WorkforceSupply, Location, Skill).join(Location).outerjoin(Skill)
    if matched_loc:
        gap_q = gap_q.filter(Location.id == matched_loc.id)
    elif matched_state:
        gap_q = gap_q.filter(Location.state == matched_state)

    gap_rows = gap_q.all()
    gaps = []
    for ws, loc, sk in gap_rows:
        shortage = ws.predicted_demand - ws.available_supply
        gaps.append(
            {
                "state": loc.state,
                "district": loc.district,
                "industry": ws.industry,
                "role": ws.job_role,
                "skill": sk.name if sk else ws.skill_category,
                "demand": ws.predicted_demand,
                "supply": ws.available_supply,
                "gap": shortage,
            }
        )
    gaps.sort(key=lambda x: x["gap"], reverse=True)

    # Emerging skills
    emerging_skills = (
        db.query(Skill)
        .filter(Skill.is_emerging == True)
        .order_by(Skill.growth_velocity_pct.desc())
        .limit(6)
        .all()
    )

    # Courses
    course_q = db.query(TrainingCourse).join(Location)
    if matched_loc:
        course_q = course_q.filter(Location.id == matched_loc.id)
    elif matched_state:
        course_q = course_q.filter(Location.state == matched_state)
    courses = course_q.limit(5).all()

    # Alerts
    alerts = db.query(Alert).filter(Alert.is_resolved == False).limit(4).all()

    total_jobs = db.query(func.sum(JobPosting.openings_count)).scalar() or 0

    return {
        "matched_district": matched_loc.district if matched_loc else None,
        "matched_state": matched_loc.state if matched_loc else matched_state,
        "top_gaps": gaps[:5],
        "emerging_skills": [
            {"name": s.name, "sector": s.sector, "growth_pct": s.growth_velocity_pct}
            for s in emerging_skills
        ],
        "recommended_courses": [
            {"title": c.title, "sector": c.sector, "priority": c.priority_level, "capacity": c.batch_capacity}
            for c in courses
        ],
        "alerts": [{"title": a.title, "severity": a.severity} for a in alerts],
        "total_openings_tracked": int(total_jobs),
    }


def _build_local_response(query: str, lang: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
    q_low = query.lower()
    region_label = ctx["matched_district"] or ctx["matched_state"] or "Gujarat & India"
    top_gaps = ctx["top_gaps"]
    emerging = ctx["emerging_skills"]
    courses = ctx["recommended_courses"]

    # Build grounded bullets
    gap_lines_en = [
        f"• {g['skill']} ({g['industry']} in {g['district']}): Demand {g['demand']:,} vs Supply {g['supply']:,} → Shortage of {g['gap']:,}"
        for g in top_gaps[:3]
    ]
    course_lines_en = [
        f"• {c['title']} ({c['sector']}, Priority: {c['priority']}, Batch Capacity: {c['capacity']})"
        for c in courses[:3]
    ]
    emerging_lines_en = [
        f"• {e['name']} ({e['sector']}): +{e['growth_pct']}% projected growth velocity"
        for e in emerging[:4]
    ]

    if lang == "hi":
        intro = f"**कौशलविज़न AI विश्लेषण ({region_label})**\nप्लेटफ़ॉर्म डेटाबेस के आधार पर मुख्य निष्कर्ष:"
        if any(k in q_low for k in ["course", "training", "institute", "प्रशिक्षण", "कोर्स", "संस्थान"]):
            body = "\n".join(
                [
                    "प्रशिक्षण संस्थानों को उच्च कौशल कमी वाले क्षेत्रों में ये पाठ्यक्रम शुरू/विस्तारित करने चाहिए:",
                    *[f"• {c['title']} ({c['sector']} — प्राथमिकता: {c['priority']}, क्षमता: {c['capacity']})" for c in courses[:3]],
                    "\n**मुख्य कारण (Skill Gap डेटा):**",
                    *[f"• {g['district']} में {g['skill']}: मांग {g['demand']:,}, उपलब्धता {g['supply']:,} (कमी: {g['gap']:,})" for g in top_gaps[:3]],
                ]
            )
        elif any(k in q_low for k in ["student", "learn", "career", "छात्र", "सीखें", "भविष्य"]):
            body = "\n".join(
                [
                    "भविष्य की नौकरियों के लिए छात्रों को इन उभरते कौशलों (Emerging Skills) पर ध्यान देना चाहिए:",
                    *[f"• {e['name']} ({e['sector']}): +{e['growth_pct']}% वृद्धि दर" for e in emerging[:4]],
                    "\nअनुशंसित प्रशिक्षण कार्यक्रम:",
                    *[f"• {c['title']} ({c['priority']} प्राथमिकता)" for c in courses[:2]],
                ]
            )
        else:
            body = "\n".join(
                [
                    f"**{region_label} में प्रमुख कौशल कमी और मांग:**",
                    *[f"• {g['skill']} ({g['industry']}, {g['district']}): मांग {g['demand']:,} बनाम उपलब्धता {g['supply']:,} → {g['gap']:,} की कमी" for g in top_gaps[:3]],
                    "\n**तेज़ी से बढ़ते कौशल:**",
                    *[f"• {e['name']} (+{e['growth_pct']}%)" for e in emerging[:3]],
                ]
            )
        footer = "\n\n_डेटा स्रोत: KaushalVision AI सैंपल एवं रीजनल डेमो डेटासेट (NCS/PLFS संरचना पर आधारित)।_"
        answer = f"{intro}\n\n{body}{footer}"

    elif lang == "gu":
        intro = f"**કૌશલવિઝન AI વિશ્લેષણ ({region_label})**\nપ્લેટફોર્મ ડેટાબેઝના આધારે મુખ્ય તારણો:"
        if any(k in q_low for k in ["course", "training", "institute", "તાલીમ", "કોર્સ", "સંસ્થા"]):
            body = "\n".join(
                [
                    "તાલીમ સંસ્થાઓએ નીચેના ઉચ્ચ-અછત ક્ષેત્રોમાં અભ્યાસક્રમો શરૂ અથવા વિસ્તૃત કરવા જોઈએ:",
                    *[f"• {c['title']} ({c['sector']} — પ્રાથમિકતા: {c['priority']}, ક્ષમતા: {c['capacity']})" for c in courses[:3]],
                    "\n**કૌશલ્ય અંતર (Skill Gap) આધાર:**",
                    *[f"• {g['district']} માં {g['skill']}: માંગ {g['demand']:,}, ઉપલબ્ધતા {g['supply']:,} (અછત: {g['gap']:,})" for g in top_gaps[:3]],
                ]
            )
        elif any(k in q_low for k in ["student", "learn", "career", "વિદ્યાર્થી", "શીખવું", "ભવિષ્ય"]):
            body = "\n".join(
                [
                    "ભવિષ્યની નોકરીઓ માટે વિદ્યાર્થીઓએ આ ઝડપથી વિકસતા કૌશલ્યો શીખવા જોઈએ:",
                    *[f"• {e['name']} ({e['sector']}): +{e['growth_pct']}% વૃદ્ધિ દર" for e in emerging[:4]],
                    "\nભલામણ કરેલ તાલીમ કોર્સ:",
                    *[f"• {c['title']} ({c['priority']} પ્રાથમિકતા)" for c in courses[:2]],
                ]
            )
        else:
            body = "\n".join(
                [
                    f"**{region_label} માં મુખ્ય કૌશલ્ય માંગ અને અછત:**",
                    *[f"• {g['skill']} ({g['industry']}, {g['district']}): માંગ {g['demand']:,} સામે ઉપલબ્ધતા {g['supply']:,} → {g['gap']:,} ની અછત" for g in top_gaps[:3]],
                    "\n**ઝડપથી વિકસતા કૌશલ્યો:**",
                    *[f"• {e['name']} (+{e['growth_pct']}%)" for e in emerging[:3]],
                ]
            )
        footer = "\n\n_ડેટા સ્ત્રોત: KaushalVision AI સેમ્પલ અને પ્રાદેશિક ડેમો ડેટાસેટ (NCS/PLFS માળખા પર આધારિત)._"
        answer = f"{intro}\n\n{body}{footer}"

    else:
        if any(k in q_low for k in ["course", "training", "institute", "introduce"]):
            body = "\n".join(
                [
                    f"**Recommended Training Courses to Introduce / Expand ({region_label}):**",
                    *course_lines_en,
                    "\n**Why these are prioritized (Demand vs. Supply Gap):**",
                    *gap_lines_en,
                ]
            )
        elif any(k in q_low for k in ["student", "learn", "future jobs", "career"]):
            body = "\n".join(
                [
                    "**Top High-Growth Skills Students Should Prioritize:**",
                    *emerging_lines_en,
                    "\n**Recommended NSQF-Aligned Programs:**",
                    *course_lines_en,
                ]
            )
        elif any(k in q_low for k in ["industry", "shortage", "gap"]):
            body = "\n".join(
                [
                    f"**Critical Skill Shortages in {region_label} (Formula: Predicted Demand − Available Supply):**",
                    *gap_lines_en,
                    "\n**Suggested Capacity Action:**",
                    *course_lines_en[:2],
                ]
            )
        else:
            body = "\n".join(
                [
                    f"**Labour Market & Skill Intelligence for {region_label}:**",
                    *gap_lines_en,
                    "\n**Fastest-Growing Emerging Skills:**",
                    *emerging_lines_en[:3],
                    "\n**Top Recommended Training Interventions:**",
                    *course_lines_en[:2],
                ]
            )
        answer = (
            f"{body}\n\n"
            f"_Explanation: Ranked directly from KaushalVision AI's live database ({ctx['total_openings_tracked']:,} tracked openings; "
            "clearly labelled demonstration & regional sample dataset)._"
        )

    return {
        "reply": answer,
        "language": lang,
        "engine": "KaushalVision Local DB-Grounded Intelligence Fallback",
        "context_used": ctx,
    }


async def ask_kaushal_assistant(db: Session, message: str, language: str = "auto") -> Dict[str, Any]:
    lang = _detect_language(message, language)
    ctx = _gather_platform_context(db, message)

    # Optional external LLM call if user configured OPENAI_API_KEY
    if settings.openai_api_key:
        try:
            lang_name = {"en": "English", "hi": "Hindi", "gu": "Gujarati"}[lang]
            system_prompt = (
                f"You are KAUSHAL AI, India's labour market & skill intelligence assistant. Reply in {lang_name}. "
                "Ground every answer strictly in this live platform context JSON, explain why, and state that regional "
                "figures are from KaushalVision's demonstration/sample dataset unless marked verified.\n"
                f"Context: {json.dumps(ctx)}"
            )
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": message},
                        ],
                        "temperature": 0.3,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return {
                        "reply": content,
                        "language": lang,
                        "engine": "OpenAI + Platform DB RAG",
                        "context_used": ctx,
                    }
        except Exception:
            pass

    return _build_local_response(message, lang, ctx)
