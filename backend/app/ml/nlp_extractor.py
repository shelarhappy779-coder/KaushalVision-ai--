import json
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from spacy.matcher import PhraseMatcher
from sqlalchemy.orm import Session

from app.models import Skill

# Curated Indian NSQF / Sector Skill Taxonomy for high-precision NLP matching
BUILTIN_SKILL_ONTOLOGY = [
    {"name": "Solar Installation", "category": "Technical", "sector": "Renewable Energy", "aliases": ["solar installation", "solar panel installation", "panel installation", "pv installation", "rooftop solar", "solar pv", "solar module mounting"], "related": ["Electrical Wiring", "Electrical Safety", "Inverter Commissioning"]},
    {"name": "Electrical Wiring", "category": "Technical", "sector": "Renewable Energy", "aliases": ["electrical wiring", "ac/dc wiring", "dc wiring", "cabling", "panel wiring", "conduit wiring"], "related": ["Electrical Safety", "Solar Installation", "Circuit Testing"]},
    {"name": "Electrical Safety", "category": "Technical", "sector": "Renewable Energy", "aliases": ["electrical safety", "high voltage safety", "earthing", "lockout tagout", "loto", "ppe compliance"], "related": ["Workplace Safety & Compliance", "Electrical Wiring"]},
    {"name": "Maintenance", "category": "Technical", "sector": "Precision Manufacturing", "aliases": ["maintenance", "preventive maintenance", "corrective maintenance", "servicing", "equipment repair", "troubleshooting"], "related": ["Quality Control & Six Sigma", "Diagnostics"]},
    {"name": "EV Battery Diagnostics", "category": "Technical", "sector": "Electric Vehicles", "aliases": ["ev battery diagnostics", "bms", "battery management system", "lithium-ion battery", "ev battery", "cell balancing"], "related": ["Power Electronics", "Electrical Safety"]},
    {"name": "Power Electronics", "category": "Technical", "sector": "Electric Vehicles", "aliases": ["power electronics", "inverter testing", "motor controller", "dc-dc converter", "igbt"], "related": ["EV Battery Diagnostics", "Electrical Wiring"]},
    {"name": "CNC Machining", "category": "Technical", "sector": "Precision Manufacturing", "aliases": ["cnc machining", "cnc programming", "vmc", "lathe operation", "cad/cam", "g-code"], "related": ["Quality Control & Six Sigma", "Maintenance"]},
    {"name": "Industrial Automation & PLC", "category": "Technical", "sector": "Precision Manufacturing", "aliases": ["plc", "scada", "industrial automation", "robotics", "mechatronics", "hmi programming"], "related": ["Maintenance", "Power Electronics"]},
    {"name": "Semiconductor Cleanroom Ops", "category": "Technical", "sector": "Semiconductor & Electronics", "aliases": ["cleanroom", "wafer fabrication", "atmp", "semiconductor", "ic packaging", "vlsi"], "related": ["SMT & PCB Assembly", "Quality Control & Six Sigma"]},
    {"name": "SMT & PCB Assembly", "category": "Technical", "sector": "Semiconductor & Electronics", "aliases": ["smt", "pcb assembly", "soldering", "surface mount", "pcb testing"], "related": ["Semiconductor Cleanroom Ops", "Electrical Wiring"]},
    {"name": "Python & Machine Learning", "category": "Technical", "sector": "IT & AI Services", "aliases": ["python", "machine learning", "scikit-learn", "deep learning", "nlp", "data science", "tensorflow", "pytorch"], "related": ["Data Analytics & SQL", "Cloud Architecture & DevOps"]},
    {"name": "Cloud Architecture & DevOps", "category": "Technical", "sector": "IT & AI Services", "aliases": ["aws", "azure", "gcp", "kubernetes", "docker", "devops", "ci/cd", "terraform"], "related": ["Python & Machine Learning", "Cybersecurity & SOC"]},
    {"name": "Cybersecurity & SOC", "category": "Technical", "sector": "IT & AI Services", "aliases": ["cybersecurity", "soc", "siem", "network security", "penetration testing", "threat hunting"], "related": ["Cloud Architecture & DevOps"]},
    {"name": "Data Analytics & SQL", "category": "Technical", "sector": "BFSI & FinTech", "aliases": ["sql", "power bi", "tableau", "data analytics", "data visualization", "excel modeling"], "related": ["Python & Machine Learning", "Digital Literacy & ERP"]},
    {"name": "Smart Loom & CAD Textile", "category": "Technical", "sector": "Textiles & Apparel", "aliases": ["smart loom", "airjet loom", "textile cad", "jacquard", "weaving technology", "apparel pattern"], "related": ["Maintenance", "Quality Control & Six Sigma"]},
    {"name": "Supply Chain & WMS", "category": "Technical", "sector": "Logistics & Warehousing", "aliases": ["supply chain", "wms", "warehouse management", "inventory control", "cold chain", "sap mm"], "related": ["Digital Literacy & ERP", "Data Analytics & SQL"]},
    {"name": "Drone Agri-Spraying & GIS", "category": "Technical", "sector": "AgriTech", "aliases": ["drone", "uav", "dgca", "agri-spraying", "gis mapping", "precision agriculture"], "related": ["Maintenance", "Communication & Client Handling"]},
    {"name": "Clinical Diagnostics & Lab", "category": "Technical", "sector": "Healthcare", "aliases": ["clinical diagnostics", "pathology", "phlebotomy", "icu nursing", "medical equipment", "lab assay"], "related": ["Quality Control & Six Sigma", "Communication & Client Handling"]},
    {"name": "Green Hydrogen Operations", "category": "Technical", "sector": "Renewable Energy", "aliases": ["green hydrogen", "electrolyser", "fuel cell", "hydrogen safety", "gas handling"], "related": ["Electrical Safety", "Industrial Automation & PLC"]},
    {"name": "Quality Control & Six Sigma", "category": "Technical", "sector": "Precision Manufacturing", "aliases": ["quality control", "qa/qc", "six sigma", "iso 9001", "metrology", "inspection"], "related": ["Maintenance"]},
    {"name": "Communication & Client Handling", "category": "Soft", "sector": "Cross-Sector", "aliases": ["communication", "client handling", "teamwork", "stakeholder management", "customer service", "presentation"], "related": ["Problem Solving & Diagnostics"]},
    {"name": "Problem Solving & Diagnostics", "category": "Soft", "sector": "Cross-Sector", "aliases": ["problem solving", "analytical thinking", "root cause analysis", "diagnostics", "critical thinking"], "related": ["Maintenance"]},
    {"name": "Workplace Safety & Compliance", "category": "Soft", "sector": "Cross-Sector", "aliases": ["workplace safety", "safety compliance", "fire safety", "osha", "iso 45001"], "related": ["Electrical Safety"]},
    {"name": "Digital Literacy & ERP", "category": "Soft", "sector": "Cross-Sector", "aliases": ["erp", "digital literacy", "ms office", "sap", "reporting tools"], "related": ["Data Analytics & SQL"]},
    {"name": "Leadership & Team Coordination", "category": "Soft", "sector": "Cross-Sector", "aliases": ["team coordination", "leadership", "supervision", "shift management", "mentoring"], "related": ["Communication & Client Handling"]},
]

QUALIFICATION_PATTERNS = [
    (r"\b(b\.?\s?tech|b\.?\s?e\.?|bachelor of engineering|bachelor of technology)\b", "B.Tech / B.E."),
    (r"\b(m\.?\s?tech|m\.?\s?e\.?|mca|m\.?\s?sc)\b", "M.Tech / MCA / M.Sc"),
    (r"\b(iti|ncvt|scvt|industrial training institute)\b", "ITI / NCVT Certificate"),
    (r"\b(diploma|polytechnic)\b", "Polytechnic Diploma"),
    (r"\b(b\.?\s?sc|b\.?\s?com|b\.?\s?a|graduate|bachelor)\b", "Graduate Degree"),
    (r"\b(12th|hsc|10\+2|intermediate)\b", "12th / Higher Secondary"),
    (r"\b(10th|ssc|matric)\b", "10th / Secondary"),
    (r"\b(nsqf\s*level\s*[1-8])\b", "NSQF Certified"),
    (r"\b(dgca|rpc)\b", "DGCA Remote Pilot Certificate"),
]

ROLE_PATTERNS = [
    ("Solar Technician", [r"solar\s+(pv\s+)?technician", r"solar\s+installer", r"rooftop\s+solar\s+tech"]),
    ("EV Battery Engineer", [r"ev\s+battery", r"bms\s+engineer", r"ev\s+technician"]),
    ("Semiconductor Cleanroom Operator", [r"cleanroom", r"atmp", r"wafer\s+fab"]),
    ("CNC Machinist / Programmer", [r"cnc\s+(machinist|programmer|operator)", r"vmc\s+operator"]),
    ("PLC & Automation Engineer", [r"plc", r"automation\s+(engineer|specialist)", r"scada"]),
    ("AI / ML & Data Engineer", [r"(ai|ml|machine\s+learning|data)\s+(engineer|scientist|analyst)"]),
    ("Cloud / DevOps Engineer", [r"(cloud|devops|sre)\s+(architect|engineer)"]),
    ("Cybersecurity SOC Analyst", [r"(soc|cybersecurity)\s+analyst"]),
    ("Textile CAD & Loom Specialist", [r"(loom|textile)\s+(operator|specialist|engineer)"]),
    ("Supply Chain & WMS Coordinator", [r"(supply\s+chain|logistics|wms)\s+(coordinator|analyst|lead)"]),
    ("Clinical Lab / Healthcare Specialist", [r"(clinical|lab|nursing|diagnostics)\s+(technician|specialist|coordinator)"]),
    ("Agri-Drone Pilot", [r"(agri[-\s]?drone|uav)\s+pilot"]),
]


class SkillNLPExtractor:
    def __init__(self):
        try:
            self.nlp = spacy.load("en_core_web_sm")
            self.spacy_model = "en_core_web_sm"
        except Exception:
            self.nlp = spacy.blank("en")
            self.spacy_model = "spacy.blank('en') + PhraseMatcher"

        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        self.alias_to_skill: Dict[str, Dict[str, Any]] = {}
        corpus_docs = []
        self.corpus_skills: List[Dict[str, Any]] = []

        for item in BUILTIN_SKILL_ONTOLOGY:
            patterns = [self.nlp.make_doc(alias) for alias in item["aliases"]]
            self.matcher.add(item["name"], patterns)
            for alias in item["aliases"]:
                self.alias_to_skill[alias.lower()] = item
            corpus_docs.append(f"{item['name']} {item['sector']} {' '.join(item['aliases'])}")
            self.corpus_skills.append(item)

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 3), stop_words="english")
        self.skill_matrix = self.vectorizer.fit_transform(corpus_docs)

    def extract(self, text: str, db: Optional[Session] = None) -> Dict[str, Any]:
        clean_text = re.sub(r"\s+", " ", text or "").strip()
        if not clean_text:
            return {
                "technical_skills": [],
                "soft_skills": [],
                "qualifications": [],
                "experience": "Not specified",
                "job_roles": [],
                "industry_sectors": [],
                "related_skills": [],
                "engine_metadata": {"spacy_pipeline": self.spacy_model, "tfidf_semantic_matching": True},
            }

        doc = self.nlp(clean_text)
        matches = self.matcher(doc)

        found_scores: Dict[str, Dict[str, Any]] = {}

        # 1. Exact/PhraseMatcher hits via spaCy
        for match_id, start, end in matches:
            skill_name = self.nlp.vocab.strings[match_id]
            span_text = doc[start:end].text
            item = next((x for x in BUILTIN_SKILL_ONTOLOGY if x["name"] == skill_name), None)
            if item:
                prev = found_scores.get(skill_name)
                conf = 0.94 if len(span_text.split()) > 1 else 0.88
                if not prev or conf > prev["confidence"]:
                    found_scores[skill_name] = {
                        "name": skill_name,
                        "category": item["category"],
                        "sector": item["sector"],
                        "confidence": round(conf, 2),
                        "method": "spaCy PhraseMatcher",
                        "matched_phrase": span_text,
                    }

        # 2. TF-IDF semantic similarity fallback & augmentation
        text_vec = self.vectorizer.transform([clean_text])
        sims = cosine_similarity(text_vec, self.skill_matrix).flatten()
        for idx, sim in enumerate(sims):
            if sim >= 0.16:
                item = self.corpus_skills[idx]
                sname = item["name"]
                tfidf_conf = min(0.89, round(0.55 + float(sim) * 0.9, 2))
                if sname not in found_scores:
                    found_scores[sname] = {
                        "name": sname,
                        "category": item["category"],
                        "sector": item["sector"],
                        "confidence": tfidf_conf,
                        "method": "TF-IDF Semantic Similarity",
                        "matched_phrase": "contextual match",
                    }
                else:
                    # Boost confidence slightly when both phrase and TF-IDF agree
                    found_scores[sname]["confidence"] = round(min(0.98, found_scores[sname]["confidence"] + 0.03), 2)
                    found_scores[sname]["method"] = "spaCy + TF-IDF Ensemble"

        # 3. Augment with any custom skills from DB not in builtin ontology
        if db is not None:
            lower_text = clean_text.lower()
            db_skills = db.query(Skill).all()
            for sk in db_skills:
                if sk.name in found_scores:
                    continue
                aliases = []
                try:
                    aliases = json.loads(sk.aliases_json or "[]")
                except Exception:
                    aliases = []
                terms = [sk.name.lower()] + [a.lower() for a in aliases]
                for t in terms:
                    if t and len(t) > 2 and re.search(rf"\b{re.escape(t)}\b", lower_text):
                        cat = "Soft" if sk.category.lower() == "soft" else "Technical"
                        found_scores[sk.name] = {
                            "name": sk.name,
                            "category": cat,
                            "sector": sk.sector,
                            "confidence": 0.87,
                            "method": "Database Ontology Match",
                            "matched_phrase": t,
                        }
                        break

        technical_skills = sorted(
            [v for v in found_scores.values() if v["category"] != "Soft"],
            key=lambda x: x["confidence"],
            reverse=True,
        )
        soft_skills = sorted(
            [v for v in found_scores.values() if v["category"] == "Soft"],
            key=lambda x: x["confidence"],
            reverse=True,
        )

        # 4. Qualifications
        qualifications = []
        lower_clean = clean_text.lower()
        for pattern, label in QUALIFICATION_PATTERNS:
            if re.search(pattern, lower_clean, re.IGNORECASE):
                if label not in qualifications:
                    qualifications.append(label)
        if not qualifications:
            qualifications.append("Not explicitly stated (ITI / Diploma / Graduate recommended)")

        # 5. Experience extraction
        exp_match = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)", lower_clean
        )
        single_exp = re.search(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", lower_clean)
        if exp_match:
            experience = f"{exp_match.group(1)}–{exp_match.group(2)} years"
        elif single_exp:
            experience = f"{single_exp.group(1)}+ years"
        elif "fresher" in lower_clean or "entry level" in lower_clean:
            experience = "0–1 years (Fresher / Entry-level)"
        else:
            experience = "Not specified (0–2 years typical)"

        # 6. Job Roles
        job_roles = []
        for role_label, patterns in ROLE_PATTERNS:
            if any(re.search(p, lower_clean, re.IGNORECASE) for p in patterns):
                job_roles.append(role_label)
        if not job_roles and technical_skills:
            job_roles.append(f"{technical_skills[0]['name']} Specialist")

        # 7. Industry Sectors
        sector_counts: Dict[str, float] = {}
        for item in found_scores.values():
            sec = item["sector"]
            if sec != "Cross-Sector":
                sector_counts[sec] = sector_counts.get(sec, 0.0) + item["confidence"]
        industry_sectors = [
            k for k, _ in sorted(sector_counts.items(), key=lambda x: x[1], reverse=True)
        ]
        if not industry_sectors:
            industry_sectors = ["Cross-Sector / General Industry"]

        # 8. Related Skills
        extracted_names = set(found_scores.keys())
        related_skills = []
        for sname in extracted_names:
            item = next((x for x in BUILTIN_SKILL_ONTOLOGY if x["name"] == sname), None)
            if item:
                for rel in item.get("related", []):
                    if rel not in extracted_names and rel not in related_skills:
                        related_skills.append(rel)

        return {
            "technical_skills": technical_skills,
            "soft_skills": soft_skills,
            "qualifications": qualifications,
            "experience": experience,
            "job_roles": job_roles,
            "industry_sectors": industry_sectors,
            "related_skills": related_skills[:6],
            "engine_metadata": {
                "spacy_pipeline": self.spacy_model,
                "tfidf_semantic_matching": True,
                "total_extracted": len(technical_skills) + len(soft_skills),
            },
        }


nlp_extractor = SkillNLPExtractor()
