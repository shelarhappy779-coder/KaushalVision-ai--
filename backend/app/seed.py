import hashlib
import json
import math
import random
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models import (
    Alert,
    AuditLog,
    DataSource,
    HistoricalDemand,
    JobPosting,
    JobSkill,
    Location,
    Role,
    Skill,
    TrainingCentre,
    TrainingCourse,
    User,
    WorkforceSupply,
)
from app.security import get_password_hash


def _hash_job(title: str, company: str, district: str, industry: str) -> str:
    raw = f"{title.strip().lower()}|{company.strip().lower()}|{district.strip().lower()}|{industry.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def seed_database(db: Session):
    if db.query(Role).count() > 0:
        return

    # 1. Roles (5 required roles)
    roles_data = [
        {
            "name": "super_admin",
            "display_name": "Super Admin",
            "description": "Full platform governance, RBAC, model monitoring, data sources, and audit oversight.",
            "permissions": [
                "view_dashboard", "manage_data", "run_nlp", "run_forecast",
                "view_map", "manage_alerts", "manage_training", "run_ocr",
                "use_assistant", "export_reports", "admin_panel",
            ],
        },
        {
            "name": "gov_analyst",
            "display_name": "Government / Policy Analyst",
            "description": "State and district policy planning, skill gap monitoring, capacity optimization, and reports.",
            "permissions": [
                "view_dashboard", "manage_data", "run_nlp", "run_forecast",
                "view_map", "manage_alerts", "manage_training", "run_ocr",
                "use_assistant", "export_reports",
            ],
        },
        {
            "name": "employer",
            "display_name": "Industry / Employer",
            "description": "Upload job demand data, extract JD skills via NLP, inspect talent shortages and forecasts.",
            "permissions": [
                "view_dashboard", "manage_data", "run_nlp", "run_forecast",
                "view_map", "use_assistant", "export_reports",
            ],
        },
        {
            "name": "training_institute",
            "display_name": "Training Institute",
            "description": "Optimize batch capacity, review recommended courses, and verify trainee documents.",
            "permissions": [
                "view_dashboard", "run_nlp", "run_forecast", "view_map",
                "manage_training", "run_ocr", "use_assistant", "export_reports",
            ],
        },
        {
            "name": "student",
            "display_name": "Student / Job Seeker",
            "description": "Explore emerging career skills, regional demand, training courses, and certificate OCR.",
            "permissions": [
                "view_dashboard", "run_nlp", "view_map", "run_ocr",
                "use_assistant", "export_reports",
            ],
        },
    ]

    role_map = {}
    for r in roles_data:
        role = Role(
            name=r["name"],
            display_name=r["display_name"],
            description=r["description"],
            permissions_json=json.dumps(r["permissions"]),
        )
        db.add(role)
        db.flush()
        role_map[r["name"]] = role

    # 2. Demo Users (one per role)
    demo_pw = get_password_hash("Kaushal@2026")
    users_data = [
        ("admin@kaushalvision.in", "Aarav Mehta", "super_admin", "KaushalVision National Command", "Gujarat", "Ahmedabad"),
        ("policy@kaushalvision.in", "Dr. Priya Deshmukh", "gov_analyst", "Gujarat Skill Development Mission (Demo)", "Gujarat", "Ahmedabad"),
        ("employer@kaushalvision.in", "Rohan Patel", "employer", "SuryaGrid Renewables Pvt Ltd", "Gujarat", "Surat"),
        ("institute@kaushalvision.in", "Kavita Joshi", "training_institute", "ITI Kubernagar & Skill Hub", "Gujarat", "Vadodara"),
        ("student@kaushalvision.in", "Devansh Solanki", "student", "Gujarat Technological University", "Gujarat", "Rajkot"),
    ]
    admin_user = None
    for email, name, rname, org, st, dist in users_data:
        u = User(
            email=email,
            full_name=name,
            hashed_password=demo_pw,
            role_id=role_map[rname].id,
            organization=org,
            state=st,
            district=dist,
            is_active=True,
        )
        db.add(u)
        db.flush()
        if rname == "super_admin":
            admin_user = u

    # 3. Locations across India (Gujarat Featured)
    locations_data = [
        # Featured Gujarat Districts
        ("Gujarat", "Ahmedabad", "West", 23.0225, 72.5714, True, 4850000, "EV, Semiconductor, IT/AI, Pharmaceuticals & Renewable Energy"),
        ("Gujarat", "Surat", "West", 21.1702, 72.8311, True, 4120000, "Smart Textiles, Diamond Tech, Solar & Petrochemicals"),
        ("Gujarat", "Vadodara", "West", 22.3072, 73.1812, True, 2540000, "Power Equipment, Chemicals, Automation & Heavy Engineering"),
        ("Gujarat", "Rajkot", "West", 22.3039, 70.8022, True, 2180000, "Precision CNC, Auto Components, Foundry & Agri-Machinery"),
        ("Gujarat", "Gandhinagar", "West", 23.2156, 72.6369, True, 920000, "GIFT City FinTech, Semiconductor Fab & GovTech"),
        # Major Pan-India Hubs
        ("Maharashtra", "Mumbai", "West", 19.0760, 72.8777, False, 8200000, "FinTech, BFSI, Logistics, Media & Cloud Services"),
        ("Maharashtra", "Pune", "West", 18.5204, 73.8567, False, 4450000, "EV Mobility, SaaS, Robotics & Automotive Engineering"),
        ("Karnataka", "Bengaluru", "South", 12.9716, 77.5946, False, 6900000, "AI/ML, Aerospace, Semiconductor Design & Cloud"),
        ("Telangana", "Hyderabad", "South", 17.3850, 78.4867, False, 5600000, "Pharma Biotech, Cloud Infrastructure & Data Centers"),
        ("Tamil Nadu", "Chennai", "South", 13.0827, 80.2707, False, 5350000, "EV Manufacturing, Electronics Assembly & Port Logistics"),
        ("Delhi NCR", "New Delhi", "North", 28.6139, 77.2090, False, 7100000, "Digital Governance, Retail Tech, BFSI & Green Mobility"),
        ("Uttar Pradesh", "Lucknow", "North", 26.8467, 80.9462, False, 2900000, "Defence Corridor, Telecom, Healthcare & Solar"),
        ("Rajasthan", "Jaipur", "North", 26.9124, 75.7873, False, 2650000, "Solar Parks, Gems Tech, Handicraft Exports & IT"),
        ("West Bengal", "Kolkata", "East", 22.5726, 88.3639, False, 5100000, "IT/ITES, Leather, Maritime Logistics & Steel"),
        ("Odisha", "Bhubaneswar", "East", 20.2961, 85.8245, False, 1450000, "Metallurgy, Green Hydrogen, IT & Skill Tourism"),
        ("Kerala", "Kochi", "South", 9.9312, 76.2673, False, 1950000, "Healthcare Nursing, Maritime Tech & AI Startups"),
        ("Madhya Pradesh", "Indore", "Central", 22.7196, 75.8577, False, 2100000, "CleanTech, Pharma Manufacturing & E-Commerce"),
        ("Punjab", "Chandigarh", "North", 30.7333, 76.7794, False, 1300000, "AgriTech, Precision Tools & EdTech"),
    ]

    loc_map = {}
    for st, dist, reg, lat, lng, feat, pop, cluster in locations_data:
        loc = Location(
            state=st,
            district=dist,
            region=reg,
            latitude=lat,
            longitude=lng,
            is_featured=feat,
            population_working_age=pop,
            industrial_cluster=cluster,
        )
        db.add(loc)
        db.flush()
        loc_map[(st, dist)] = loc

    # 4. Data Sources (Honest status & provenance)
    sources_data = [
        ("National Career Service (NCS)", "NCS", "Ministry of Labour & Employment", "sample", "https://www.ncs.gov.in", "API Requires Official MoU / Institutional Key", "Government Open Portal Terms — Demo Mirror Dataset Active", 1420, "Aggregated job demand taxonomy modeled on public NCS occupation classifications."),
        ("PLFS / MoSPI Workforce Survey", "PLFS_MOSPI", "Ministry of Statistics & Programme Implementation", "sample", "https://mospi.gov.in", "Static Periodic Survey Reports (Sample Baseline)", "Open Government Data License India — Reference Baseline", 860, "Workforce availability baseline indicators adapted for regional demonstration."),
        ("e-Shram Unorganised Worker Registry", "E_SHRAM", "Ministry of Labour & Employment", "sample", "https://eshram.gov.in", "Restricted Institutional Access (Not Connected)", "Privacy-Protected National Registry — Schema Placeholder", 410, "Occupation-group structure mapped for construction, green energy, and logistics supply."),
        ("Skill India Digital Hub (SIDH)", "SIDH", "NSDC / Ministry of Skill Development & Entrepreneurship", "sample", "https://www.skillindiadigital.gov.in", "Partner API Available via NSDC Onboarding", "NSDC Partner Framework — Sample Course Catalog", 640, "Training centre capacity and NSQF-aligned course catalog baseline."),
        ("National Qualifications Register (NQR)", "NQR", "NCVET", "sample", "https://www.nqr.gov.in", "Public Search Reference — Curated Local Taxonomy", "NCVET Public Qualification Standards", 320, "NSQF levels 3–7 qualification mapping for NLP extraction and course recommendations."),
    ]
    source_map = {}
    for name, code, prov, stype, url, status_txt, lic, cnt, notes in sources_data:
        ds = DataSource(
            name=name,
            code=code,
            provider=prov,
            source_type=stype,
            api_endpoint=url,
            api_status=status_txt,
            license_info=lic,
            record_count=cnt,
            notes=notes,
        )
        db.add(ds)
        db.flush()
        source_map[code] = ds

    # 5. Skills Taxonomy (Technical, Green, Digital, Manufacturing, Soft)
    skills_data = [
        ("Solar Installation", "Green", "Renewable Energy", True, 42.5, 4, ["solar panel installation", "pv installation", "photovoltaic installation", "rooftop solar"]),
        ("Electrical Wiring", "Technical", "Renewable Energy", False, 18.2, 4, ["wiring", "electrical cabling", "ac dc wiring", "panel wiring"]),
        ("Electrical Safety", "Safety", "Renewable Energy", False, 21.0, 4, ["safety compliance", "ppe", "high voltage safety", "earthing"]),
        ("Preventive Maintenance", "Technical", "Manufacturing", False, 16.4, 4, ["maintenance", "equipment maintenance", "troubleshooting", "servicing"]),
        ("EV Battery Diagnostics", "Green", "Electric Vehicles", True, 56.8, 5, ["battery management system", "bms", "ev battery", "lithium ion diagnostics"]),
        ("Power Electronics", "Technical", "Electric Vehicles", True, 38.4, 5, ["inverter testing", "motor controller", "power converter"]),
        ("CNC Machining", "Manufacturing", "Precision Manufacturing", False, 22.1, 4, ["cnc programming", "cnc operator", "lathe", "milling", "cad cam"]),
        ("Industrial Automation & PLC", "Technical", "Precision Manufacturing", True, 34.7, 5, ["plc", "scada", "robotics", "mechatronics", "industrial iot"]),
        ("Semiconductor Cleanroom Ops", "Technical", "Semiconductor & Electronics", True, 64.2, 5, ["wafer fabrication", "cleanroom", "atmp", "ic packaging", "vlsi"]),
        ("SMT & PCB Assembly", "Technical", "Semiconductor & Electronics", True, 39.5, 4, ["pcb soldering", "surface mount technology", "electronics testing"]),
        ("Python & Machine Learning", "Digital", "IT & AI Services", True, 48.0, 6, ["python", "machine learning", "scikit-learn", "data science", "ai engineering"]),
        ("Cloud Architecture & DevOps", "Digital", "IT & AI Services", True, 41.3, 6, ["aws", "azure", "kubernetes", "docker", "ci/cd"]),
        ("Cybersecurity & SOC", "Digital", "IT & AI Services", True, 44.6, 6, ["network security", "soc analyst", "siem", "ethical hacking"]),
        ("Data Analytics & SQL", "Digital", "BFSI & FinTech", True, 36.2, 5, ["sql", "power bi", "tableau", "excel analytics", "data visualization"]),
        ("Smart Loom & CAD Textile", "Manufacturing", "Textiles & Apparel", True, 27.9, 4, ["jacquard", "textile cad", "apparel quality", "airjet loom"]),
        ("Supply Chain & WMS", "Technical", "Logistics & Warehousing", True, 29.4, 4, ["warehouse management", "inventory control", "cold chain", "sap mm"]),
        ("Drone Agri-Spraying & GIS", "Green", "AgriTech", True, 51.2, 4, ["dgca drone", "precision agriculture", "gis mapping", "uav pilot"]),
        ("Clinical Diagnostics & Lab", "Technical", "Healthcare", True, 31.8, 5, ["phlebotomy", "pathology lab", "icu nursing", "medical equipment"]),
        ("Green Hydrogen Operations", "Green", "Renewable Energy", True, 61.5, 5, ["electrolyser", "hydrogen safety", "fuel cell"]),
        ("Quality Control & Six Sigma", "Technical", "Precision Manufacturing", False, 19.6, 5, ["iso 9001", "qa qc", "six sigma", "metrology"]),
        ("Communication & Client Handling", "Soft", "Cross-Sector", False, 14.0, 4, ["communication", "teamwork", "customer service", "presentation"]),
        ("Problem Solving & Diagnostics", "Soft", "Cross-Sector", False, 17.5, 4, ["analytical thinking", "root cause analysis", "troubleshooting"]),
        ("Workplace Safety & Compliance", "Safety", "Cross-Sector", False, 15.8, 3, ["osha", "fire safety", "iso 45001", "industrial safety"]),
        ("Digital Literacy & ERP", "Soft", "Cross-Sector", False, 20.3, 3, ["ms office", "erp", "digital tools", "reporting"]),
    ]

    skill_map = {}
    for sname, cat, sec, emerg, vel, nsqf, aliases in skills_data:
        sk = Skill(
            name=sname,
            category=cat,
            sector=sec,
            is_emerging=emerg,
            growth_velocity_pct=vel,
            nsqf_level=nsqf,
            aliases_json=json.dumps(aliases),
            description=f"{sname} ({cat}) aligned to NSQF Level {nsqf} for {sec}.",
        )
        db.add(sk)
        db.flush()
        skill_map[sname] = sk

    # 6. Job Postings (diverse pan-India + Gujarat heavy)
    jobs_seed = [
        ("Solar PV Installation Technician", "SuryaGrid Renewables", "Renewable Energy", ("Gujarat", "Ahmedabad"), 20000, 32000, 1, 3, "ITI Electrical / NCVT", "We require a solar technician with solar panel installation, electrical wiring, preventive maintenance and electrical safety knowledge for rooftop & utility projects.", 45, ["Solar Installation", "Electrical Wiring", "Preventive Maintenance", "Electrical Safety"]),
        ("EV Battery Pack & BMS Engineer", "VoltDrive Mobility", "Electric Vehicles", ("Gujarat", "Ahmedabad"), 38000, 68000, 2, 5, "B.Tech / Diploma Electrical", "Hiring EV battery diagnostics engineers skilled in BMS testing, power electronics, thermal management, and workplace safety compliance.", 28, ["EV Battery Diagnostics", "Power Electronics", "Workplace Safety & Compliance"]),
        ("Semiconductor ATMP Cleanroom Technician", "NavBharat SemiFab", "Semiconductor & Electronics", ("Gujarat", "Ahmedabad"), 26000, 44000, 0, 2, "Diploma Electronics / B.Sc", "Seeking cleanroom operators for wafer dicing, semiconductor cleanroom ops, SMT & PCB assembly, and ISO quality control.", 60, ["Semiconductor Cleanroom Ops", "SMT & PCB Assembly", "Quality Control & Six Sigma"]),
        ("AI & Python Data Engineer", "GIFTFin Analytics", "IT & AI Services", ("Gujarat", "Gandhinagar"), 65000, 125000, 2, 5, "B.Tech CS / MCA", "Build ML forecasting pipelines using Python & Machine Learning, SQL data analytics, cloud architecture & DevOps on scalable clusters.", 22, ["Python & Machine Learning", "Data Analytics & SQL", "Cloud Architecture & DevOps"]),
        ("Smart Textile CAD & Loom Specialist", "Tapi LoomWorks", "Textiles & Apparel", ("Gujarat", "Surat"), 22000, 38000, 1, 4, "Diploma Textile / ITI", "Operate high-speed airjet looms, smart loom & CAD textile pattern design, preventive maintenance, and quality control.", 50, ["Smart Loom & CAD Textile", "Preventive Maintenance", "Quality Control & Six Sigma"]),
        ("Green Hydrogen Plant Operator", "KutchClean Energy", "Renewable Energy", ("Gujarat", "Surat"), 32000, 54000, 2, 5, "Diploma Chemical / Electrical", "Manage electrolyser skids with green hydrogen operations, electrical safety, industrial automation & PLC monitoring.", 18, ["Green Hydrogen Operations", "Electrical Safety", "Industrial Automation & PLC"]),
        ("PLC & Robotics Maintenance Specialist", "Baroda Automation Systems", "Precision Manufacturing", ("Gujarat", "Vadodara"), 30000, 52000, 2, 5, "Diploma Mechatronics / B.E.", "Configure Siemens/Allen-Bradley PLC SCADA lines, industrial automation & PLC, preventive maintenance, and root cause troubleshooting.", 30, ["Industrial Automation & PLC", "Preventive Maintenance", "Problem Solving & Diagnostics"]),
        ("Precision CNC & VMC Programmer", "Saurashtra Forge & Auto", "Precision Manufacturing", ("Gujarat", "Rajkot"), 22000, 40000, 1, 4, "ITI Turner / Fitter / Diploma", "Program 5-axis CNC machining centers, CAD/CAM toolpaths, metrology quality control & Six Sigma inspection.", 55, ["CNC Machining", "Quality Control & Six Sigma", "Workplace Safety & Compliance"]),
        ("Agri-Drone Pilot & GIS Analyst", "KrishiSky Tech", "AgriTech", ("Gujarat", "Rajkot"), 24000, 42000, 0, 2, "12th + DGCA RPC", "Operate agricultural spraying UAVs, drone agri-spraying & GIS field mapping, and farmer communication.", 24, ["Drone Agri-Spraying & GIS", "Communication & Client Handling"]),
        ("Cold-Chain & WMS Logistics Coordinator", "WestPort Logistics", "Logistics & Warehousing", ("Gujarat", "Ahmedabad"), 24000, 40000, 1, 3, "Any Graduate / Diploma", "Manage automated warehouse management systems, inventory control, ERP digital literacy, and supply chain KPIs.", 32, ["Supply Chain & WMS", "Digital Literacy & ERP", "Communication & Client Handling"]),
        ("Cloud Security & SOC Analyst", "CyberShield India", "IT & AI Services", ("Karnataka", "Bengaluru"), 70000, 140000, 2, 6, "B.E. / B.Tech", "24x7 threat hunting, cybersecurity & SOC monitoring, cloud architecture & DevOps hardening, and Python scripting.", 35, ["Cybersecurity & SOC", "Cloud Architecture & DevOps", "Python & Machine Learning"]),
        ("EV Powertrain Assembly Technician", "Deccan EV Works", "Electric Vehicles", ("Maharashtra", "Pune"), 25000, 42000, 1, 3, "ITI / Diploma Automobile", "Assemble traction motors, EV battery diagnostics, power electronics testing, and workplace safety compliance.", 48, ["EV Battery Diagnostics", "Power Electronics", "Workplace Safety & Compliance"]),
        ("FinTech Data & Risk Analyst", "Bandra Capital Tech", "BFSI & FinTech", ("Maharashtra", "Mumbai"), 60000, 115000, 2, 4, "B.Tech / MBA / M.Sc Stats", "Credit risk modeling using Data Analytics & SQL, Python & Machine Learning, and stakeholder communication.", 26, ["Data Analytics & SQL", "Python & Machine Learning", "Communication & Client Handling"]),
        ("Biopharma QC & Clinical Lab Specialist", "GenomeValley Labs", "Healthcare", ("Telangana", "Hyderabad"), 28000, 50000, 1, 4, "B.Sc / M.Sc Biotech / MLT", "Perform clinical diagnostics & lab assays, quality control & Six Sigma documentation, and digital ERP logging.", 34, ["Clinical Diagnostics & Lab", "Quality Control & Six Sigma", "Digital Literacy & ERP"]),
        ("Electronics SMT & EV Harness Lead", "Coromandel Electro", "Semiconductor & Electronics", ("Tamil Nadu", "Chennai"), 24000, 42000, 1, 3, "Diploma ECE / ITI", "High-volume SMT & PCB assembly line supervision, industrial automation & PLC checks, and electrical safety.", 44, ["SMT & PCB Assembly", "Industrial Automation & PLC", "Electrical Safety"]),
        ("Utility Solar Park Commissioning Lead", "TharSun Infra", "Renewable Energy", ("Rajasthan", "Jaipur"), 28000, 48000, 2, 5, "Diploma / B.E. Electrical", "Lead 50MW utility solar installation, high-voltage electrical wiring, electrical safety audits, and team coordination.", 25, ["Solar Installation", "Electrical Wiring", "Electrical Safety", "Communication & Client Handling"]),
        ("Port & Maritime Supply Chain Analyst", "EastCoast Logistics", "Logistics & Warehousing", ("West Bengal", "Kolkata"), 26000, 46000, 1, 4, "Graduate / MBA Supply Chain", "Optimize container yard turnaround using Supply Chain & WMS, Data Analytics & SQL, and Digital Literacy & ERP.", 20, ["Supply Chain & WMS", "Data Analytics & SQL", "Digital Literacy & ERP"]),
        ("Critical Care & Telehealth Coordinator", "Malabar MedTech", "Healthcare", ("Kerala", "Kochi"), 28000, 52000, 1, 4, "B.Sc Nursing / Allied Health", "Manage ICU telemetry, clinical diagnostics & lab coordination, and empathetic patient communication.", 29, ["Clinical Diagnostics & Lab", "Communication & Client Handling", "Digital Literacy & ERP"]),
        ("Smart Grid & Rooftop Solar Technician", "Awadh Urja Nigam", "Renewable Energy", ("Uttar Pradesh", "Lucknow"), 19000, 31000, 0, 2, "ITI Electrician", "Install residential and PM-Surya Ghar rooftop solar installation systems with electrical wiring and safety.", 52, ["Solar Installation", "Electrical Wiring", "Electrical Safety"]),
        ("Green Hydrogen & Metallurgy Engineer", "Kalinga CleanSteel", "Renewable Energy", ("Odisha", "Bhubaneswar"), 42000, 75000, 2, 5, "B.Tech Metallurgy / Chem", "Operate pilot green hydrogen operations for DRI steelmaking with PLC automation and safety compliance.", 16, ["Green Hydrogen Operations", "Industrial Automation & PLC", "Workplace Safety & Compliance"]),
        ("E-Commerce Fulfillment & WMS Lead", "Malwa Supply Hub", "Logistics & Warehousing", ("Madhya Pradesh", "Indore"), 22000, 36000, 1, 3, "B.Com / BBA", "Automate sortation hubs with Supply Chain & WMS, Digital Literacy & ERP, and problem solving.", 27, ["Supply Chain & WMS", "Digital Literacy & ERP", "Problem Solving & Diagnostics"]),
        ("AI GovTech Full-Stack Engineer", "Yamuna Digital Mission", "IT & AI Services", ("Delhi NCR", "New Delhi"), 58000, 110000, 2, 5, "B.Tech / MCA", "Deploy citizen intelligence APIs using Python & Machine Learning, Cloud Architecture & DevOps, and Data Analytics & SQL.", 24, ["Python & Machine Learning", "Cloud Architecture & DevOps", "Data Analytics & SQL"]),
        ("Precision Agri-Machinery CNC Specialist", "Sutlej Tools Ltd", "Precision Manufacturing", ("Punjab", "Chandigarh"), 24000, 40000, 1, 4, "ITI / Diploma Mech", "Machine precision harvester gears via CNC Machining, Preventive Maintenance, and Quality Control.", 31, ["CNC Machining", "Preventive Maintenance", "Quality Control & Six Sigma"]),
    ]

    for title, comp, ind, loc_key, mins, maxs, exmin, exmax, qual, desc, openings, s_names in jobs_seed:
        loc = loc_map[loc_key]
        jp = JobPosting(
            title=title,
            company=comp,
            industry=ind,
            location_id=loc.id,
            min_salary=mins,
            max_salary=maxs,
            experience_min=exmin,
            experience_max=exmax,
            qualification=qual,
            description=desc,
            openings_count=openings,
            source_type="sample",
            data_source_id=source_map["NCS"].id,
            content_hash=_hash_job(title, comp, loc.district, ind),
            posted_year=2026,
            posted_month=11,
            created_by=admin_user.id if admin_user else None,
        )
        db.add(jp)
        db.flush()
        for sname in s_names:
            sk = skill_map.get(sname)
            if sk:
                db.add(JobSkill(job_id=jp.id, skill_id=sk.id, confidence=0.92, extraction_method="nlp", is_verified=True))

    # 7. Workforce Supply & Skill Gap rows (Skill Gap = Predicted Demand - Estimated Supply)
    gap_rows = [
        # Gujarat - Ahmedabad (High Shortage in Green, Semi, EV, AI)
        (("Gujarat", "Ahmedabad"), "Renewable Energy", "Solar PV Technician", "Solar Installation", "Green", 5400, 2150),
        (("Gujarat", "Ahmedabad"), "Semiconductor & Electronics", "Cleanroom Fabrication Tech", "Semiconductor Cleanroom Ops", "Technical", 3800, 920),
        (("Gujarat", "Ahmedabad"), "Electric Vehicles", "EV Battery Diagnostics Specialist", "EV Battery Diagnostics", "Green", 3100, 1180),
        (("Gujarat", "Ahmedabad"), "IT & AI Services", "Applied ML & Data Engineer", "Python & Machine Learning", "Digital", 4200, 2750),
        (("Gujarat", "Ahmedabad"), "Logistics & Warehousing", "WMS Operations Coordinator", "Supply Chain & WMS", "Technical", 2400, 2380),
        # Gujarat - Surat
        (("Gujarat", "Surat"), "Textiles & Apparel", "Smart Loom & CAD Operator", "Smart Loom & CAD Textile", "Manufacturing", 4900, 2300),
        (("Gujarat", "Surat"), "Renewable Energy", "Solar Rooftop Installer", "Solar Installation", "Green", 3600, 1350),
        (("Gujarat", "Surat"), "Renewable Energy", "Green Hydrogen Plant Tech", "Green Hydrogen Operations", "Green", 1900, 420),
        (("Gujarat", "Surat"), "Precision Manufacturing", "Preventive Maintenance Tech", "Preventive Maintenance", "Technical", 2200, 2450),  # Surplus example!
        # Gujarat - Vadodara
        (("Gujarat", "Vadodara"), "Precision Manufacturing", "PLC & Automation Engineer", "Industrial Automation & PLC", "Technical", 3400, 1450),
        (("Gujarat", "Vadodara"), "Renewable Energy", "Electrical Safety & Grid Tech", "Electrical Safety", "Safety", 2700, 1600),
        (("Gujarat", "Vadodara"), "Electric Vehicles", "Power Electronics Tester", "Power Electronics", "Technical", 2100, 880),
        # Gujarat - Rajkot
        (("Gujarat", "Rajkot"), "Precision Manufacturing", "5-Axis CNC Programmer", "CNC Machining", "Manufacturing", 4600, 2100),
        (("Gujarat", "Rajkot"), "AgriTech", "DGCA Agri-Drone Pilot", "Drone Agri-Spraying & GIS", "Green", 1800, 520),
        (("Gujarat", "Rajkot"), "Precision Manufacturing", "Metrology & QC Inspector", "Quality Control & Six Sigma", "Technical", 2300, 1850),
        # Gujarat - Gandhinagar
        (("Gujarat", "Gandhinagar"), "IT & AI Services", "Cloud & DevOps Architect", "Cloud Architecture & DevOps", "Digital", 2900, 1420),
        (("Gujarat", "Gandhinagar"), "BFSI & FinTech", "FinTech Data Analyst", "Data Analytics & SQL", "Digital", 3200, 1950),
        # Pan-India Hubs
        (("Maharashtra", "Mumbai"), "BFSI & FinTech", "Risk & SQL Data Analyst", "Data Analytics & SQL", "Digital", 6800, 4900),
        (("Maharashtra", "Mumbai"), "Logistics & Warehousing", "Port Supply Chain Specialist", "Supply Chain & WMS", "Technical", 4100, 3200),
        (("Maharashtra", "Pune"), "Electric Vehicles", "EV Battery & BMS Engineer", "EV Battery Diagnostics", "Green", 5200, 2150),
        (("Maharashtra", "Pune"), "Precision Manufacturing", "Industrial Robotics & PLC Tech", "Industrial Automation & PLC", "Technical", 4300, 2600),
        (("Karnataka", "Bengaluru"), "IT & AI Services", "AI / ML Systems Engineer", "Python & Machine Learning", "Digital", 9400, 6200),
        (("Karnataka", "Bengaluru"), "IT & AI Services", "SOC Cybersecurity Analyst", "Cybersecurity & SOC", "Digital", 5100, 2400),
        (("Telangana", "Hyderabad"), "Healthcare", "Clinical Biotech Lab Tech", "Clinical Diagnostics & Lab", "Technical", 3900, 2100),
        (("Telangana", "Hyderabad"), "IT & AI Services", "Cloud Infrastructure Engineer", "Cloud Architecture & DevOps", "Digital", 5600, 3900),
        (("Tamil Nadu", "Chennai"), "Semiconductor & Electronics", "SMT & PCB Assembly Tech", "SMT & PCB Assembly", "Technical", 5800, 2650),
        (("Tamil Nadu", "Chennai"), "Electric Vehicles", "EV Powertrain Specialist", "Power Electronics", "Technical", 4400, 2100),
        (("Delhi NCR", "New Delhi"), "IT & AI Services", "GovTech AI & Cloud Developer", "Python & Machine Learning", "Digital", 5900, 4400),
        (("Rajasthan", "Jaipur"), "Renewable Energy", "Utility Solar Park Technician", "Solar Installation", "Green", 4700, 1950),
        (("Uttar Pradesh", "Lucknow"), "Renewable Energy", "Rooftop Solar Installer", "Solar Installation", "Green", 4500, 1650),
        (("West Bengal", "Kolkata"), "Logistics & Warehousing", "Cold-Chain & WMS Analyst", "Supply Chain & WMS", "Technical", 3100, 3250),  # Surplus
        (("Odisha", "Bhubaneswar"), "Renewable Energy", "Green Hydrogen Operator", "Green Hydrogen Operations", "Green", 2400, 750),
        (("Kerala", "Kochi"), "Healthcare", "Telehealth & ICU Diagnostics", "Clinical Diagnostics & Lab", "Technical", 3300, 3400),  # Slight surplus
        (("Madhya Pradesh", "Indore"), "Logistics & Warehousing", "Fulfillment WMS Coordinator", "Supply Chain & WMS", "Technical", 2800, 1900),
        (("Punjab", "Chandigarh"), "Precision Manufacturing", "CNC Agri-Tooling Tech", "CNC Machining", "Manufacturing", 2600, 2150),
    ]

    for loc_key, ind, role_title, sname, scat, dem, sup in gap_rows:
        db.add(
            WorkforceSupply(
                location_id=loc_map[loc_key].id,
                industry=ind,
                job_role=role_title,
                skill_id=skill_map[sname].id if sname in skill_map else None,
                skill_category=scat,
                predicted_demand=dem,
                available_supply=sup,
                year=2026,
                provenance="sample",
                data_source_id=source_map["PLFS_MOSPI"].id,
            )
        )

    # 8. Historical Demand Time Series (36 monthly points: 2024-01 .. 2026-12) for real ML forecasting
    rng = random.Random(42)
    series_configs = [
        (("Gujarat", "Ahmedabad"), "Renewable Energy", "Solar Installation", 2800, 72.0, 180.0, 24000),
        (("Gujarat", "Ahmedabad"), "Semiconductor & Electronics", "Semiconductor Cleanroom Ops", 1500, 64.0, 110.0, 32000),
        (("Gujarat", "Ahmedabad"), "Electric Vehicles", "EV Battery Diagnostics", 1450, 48.0, 95.0, 35000),
        (("Gujarat", "Ahmedabad"), "IT & AI Services", "Python & Machine Learning", 2400, 50.0, 130.0, 68000),
        (("Gujarat", "Surat"), "Textiles & Apparel", "Smart Loom & CAD Textile", 2900, 55.0, 160.0, 26000),
        (("Gujarat", "Surat"), "Renewable Energy", "Solar Installation", 1900, 46.0, 120.0, 23000),
        (("Gujarat", "Vadodara"), "Precision Manufacturing", "Industrial Automation & PLC", 2000, 39.0, 100.0, 34000),
        (("Gujarat", "Rajkot"), "Precision Manufacturing", "CNC Machining", 2700, 52.0, 140.0, 27000),
        (("Gujarat", "Gandhinagar"), "IT & AI Services", "Cloud Architecture & DevOps", 1600, 36.0, 90.0, 62000),
        (("Maharashtra", "Pune"), "Electric Vehicles", "EV Battery Diagnostics", 2700, 68.0, 150.0, 38000),
        (("Maharashtra", "Mumbai"), "BFSI & FinTech", "Data Analytics & SQL", 4100, 75.0, 200.0, 64000),
        (("Karnataka", "Bengaluru"), "IT & AI Services", "Python & Machine Learning", 5600, 105.0, 260.0, 78000),
        (("Tamil Nadu", "Chennai"), "Semiconductor & Electronics", "SMT & PCB Assembly", 3100, 74.0, 175.0, 28000),
        (("Rajasthan", "Jaipur"), "Renewable Energy", "Solar Installation", 2300, 65.0, 150.0, 22000),
        (("Telangana", "Hyderabad"), "Healthcare", "Clinical Diagnostics & Lab", 2200, 47.0, 115.0, 30000),
    ]

    periods = []
    for yr in (2024, 2025, 2026):
        for mo in range(1, 13):
            periods.append(f"{yr}-{mo:02d}")

    for loc_key, ind, sname, base, slope, amp, sal in series_configs:
        loc_id = loc_map[loc_key].id
        for t, p in enumerate(periods):
            seasonal = amp * math.sin(2 * math.pi * (t % 12) / 12.0)
            noise = rng.uniform(-0.035, 0.035) * base
            demand = max(120, int(round(base + slope * t + seasonal + noise)))
            supply = max(80, int(round(demand * (0.42 + 0.002 * t) + rng.uniform(-45, 45))))
            db.add(
                HistoricalDemand(
                    location_id=loc_id,
                    industry=ind,
                    skill_name=sname,
                    period_date=p,
                    demand_count=demand,
                    supply_count=supply,
                    avg_salary=sal + t * 180,
                    provenance="sample",
                )
            )

    # 9. Training Courses & Centres
    courses_data = [
        ("SuryaMitra Solar PV Installation & Grid Safety", "Renewable Energy", ["Solar Installation", "Electrical Wiring", "Electrical Safety"], 12, 4, 240, 215, ("Gujarat", "Ahmedabad"), "Critical", "GSDM / NSDC Partner", 84.5),
        ("EV Battery Management & High-Voltage Diagnostics", "Electric Vehicles", ["EV Battery Diagnostics", "Power Electronics", "Electrical Safety"], 16, 5, 160, 148, ("Gujarat", "Ahmedabad"), "Critical", "i-Hub & ITI Partner", 88.0),
        ("Semiconductor Cleanroom & ATMP Operations", "Semiconductor & Electronics", ["Semiconductor Cleanroom Ops", "SMT & PCB Assembly", "Quality Control & Six Sigma"], 20, 5, 120, 112, ("Gujarat", "Ahmedabad"), "Critical", "Semicon Skill Academy", 91.0),
        ("Smart Airjet Loom & Textile CAD Engineering", "Textiles & Apparel", ["Smart Loom & CAD Textile", "Preventive Maintenance", "Quality Control & Six Sigma"], 12, 4, 300, 245, ("Gujarat", "Surat"), "High", "Surat Textile Skill Centre", 81.0),
        ("Industrial PLC, SCADA & Robotics Technician", "Precision Manufacturing", ["Industrial Automation & PLC", "Preventive Maintenance", "Problem Solving & Diagnostics"], 16, 5, 180, 155, ("Gujarat", "Vadodara"), "High", "Government ITI Vadodara", 86.0),
        ("5-Axis CNC Machining & Metrology Specialist", "Precision Manufacturing", ["CNC Machining", "Quality Control & Six Sigma", "Workplace Safety & Compliance"], 16, 4, 260, 225, ("Gujarat", "Rajkot"), "Critical", "Rajkot Engineering Tool Room", 83.0),
        ("DGCA Agri-Drone Pilot & GIS Precision Ops", "AgriTech", ["Drone Agri-Spraying & GIS", "Communication & Client Handling"], 6, 4, 140, 110, ("Gujarat", "Rajkot"), "High", "AgriSkill RPTO Gujarat", 79.0),
        ("Applied Python, ML & Cloud Data Engineering", "IT & AI Services", ["Python & Machine Learning", "Cloud Architecture & DevOps", "Data Analytics & SQL"], 24, 6, 200, 178, ("Gujarat", "Gandhinagar"), "High", "GIFT Digital Talent Lab", 89.0),
        ("EV Powertrain & BMS Specialist (Pune Hub)", "Electric Vehicles", ["EV Battery Diagnostics", "Power Electronics"], 16, 5, 220, 198, ("Maharashtra", "Pune"), "Critical", "Auto Cluster Skill Hub", 87.5),
        ("Cloud SOC & Cybersecurity Operations", "IT & AI Services", ["Cybersecurity & SOC", "Cloud Architecture & DevOps"], 20, 6, 180, 162, ("Karnataka", "Bengaluru"), "High", "NASSCOM FutureSkills Hub", 90.0),
        ("SMT PCB Assembly & Electronics QA", "Semiconductor & Electronics", ["SMT & PCB Assembly", "Quality Control & Six Sigma"], 12, 4, 280, 240, ("Tamil Nadu", "Chennai"), "High", "TNSDC Electronics Hub", 85.0),
        ("Utility Solar Park Commissioning & Safety", "Renewable Energy", ["Solar Installation", "Electrical Wiring", "Electrical Safety"], 12, 4, 200, 170, ("Rajasthan", "Jaipur"), "Critical", "Rajasthan Skill University", 82.0),
    ]
    for title, sec, sks, dur, nsqf, cap, enr, loc_key, prio, prov, pl in courses_data:
        db.add(
            TrainingCourse(
                title=title,
                sector=sec,
                skills_covered_json=json.dumps(sks),
                duration_weeks=dur,
                nsqf_level=nsqf,
                batch_capacity=cap,
                enrolled_count=enr,
                location_id=loc_map[loc_key].id,
                priority_level=prio,
                provider_type=prov,
                placement_rate_pct=pl,
            )
        )

    centres_data = [
        ("Government ITI Kubernagar - Green & Semicon Wing", ("Gujarat", "Ahmedabad"), "Renewable Energy & Electronics", "Government ITI", 9, 1400, 1340, True),
        ("Gujarat Kaushalya Skill Hub - Ahmedabad West", ("Gujarat", "Ahmedabad"), "EV & AI Digital", "State Skill University Centre", 7, 900, 860, True),
        ("Surat Smart Textile & Clean Energy Institute", ("Gujarat", "Surat"), "Textiles & Solar", "PPP Skill Centre", 8, 1200, 1080, True),
        ("Vadodara Automation & Power Engineering ITI", ("Gujarat", "Vadodara"), "Precision Manufacturing", "Government ITI", 6, 850, 770, True),
        ("Rajkot Precision Tooling & CNC Academy", ("Gujarat", "Rajkot"), "Precision Manufacturing & AgriTech", "MSME Tool Room", 7, 1050, 990, True),
        ("GIFT FinTech & Cloud Talent Campus", ("Gujarat", "Gandhinagar"), "IT & AI Services", "Centre of Excellence", 5, 650, 560, False),
        ("Pune EV & Robotics CoE", ("Maharashtra", "Pune"), "Electric Vehicles", "Industry CoE", 8, 1300, 1210, True),
        ("Bengaluru FutureSkills AI Campus", ("Karnataka", "Bengaluru"), "IT & AI Services", "NASSCOM Partner Hub", 10, 1800, 1590, False),
        ("Chennai Electronics & SMT Academy", ("Tamil Nadu", "Chennai"), "Semiconductor & Electronics", "State Skill Centre", 8, 1500, 1390, True),
        ("Jaipur Solar Energy Skill Park", ("Rajasthan", "Jaipur"), "Renewable Energy", "Government Skill Park", 6, 950, 890, True),
    ]
    for cname, loc_key, sec, itype, ac, cap, enr, exp in centres_data:
        db.add(
            TrainingCentre(
                name=cname,
                location_id=loc_map[loc_key].id,
                sector_focus=sec,
                institute_type=itype,
                active_courses_count=ac,
                annual_capacity=cap,
                current_enrollment=enr,
                needs_expansion=exp,
            )
        )

    # 10. Emerging Skill Early Warning Alerts
    alerts_data = [
        ("Acute Shortage: Solar PV & Grid Safety Technicians in Ahmedabad", "Critical Shortage", "Critical", ("Gujarat", "Ahmedabad"), "Gujarat - Ahmedabad", "Green", "Solar Installation", [2800, 3250, 3900, 4650, 5400], "Expand SuryaMitra Solar PV batches by +1,200 seats across Ahmedabad & Sanand ITIs immediately."),
        ("Rapid Surge (+64%): Semiconductor Cleanroom & ATMP Talent", "Emerging Industry", "Critical", ("Gujarat", "Ahmedabad"), "Gujarat - Ahmedabad", "Technical", "Semiconductor Cleanroom Ops", [1100, 1550, 2200, 2950, 3800], "Launch fast-track NSQF Level 5 Cleanroom & SMT bridge diplomas with Dholera/Sanand fab partners."),
        ("High Growth (+57%): EV Battery Diagnostics & BMS Engineers", "Rapid Skill Growth", "Critical", ("Gujarat", "Ahmedabad"), "Gujarat - Ahmedabad / Pune", "Green", "EV Battery Diagnostics", [1300, 1750, 2300, 2750, 3100], "Upgrade automotive ITI labs with BMS test benches and high-voltage safety certification."),
        ("Regional Mismatch: Smart Loom CAD Operators in Surat", "Regional Mismatch", "High", ("Gujarat", "Surat"), "Gujarat - Surat", "Manufacturing", "Smart Loom & CAD Textile", [2900, 3400, 3950, 4450, 4900], "Introduce evening upskilling modules for existing textile workers transitioning to automated airjet looms."),
        ("Critical Deficit: 5-Axis CNC & Metrology Specialists in Rajkot", "Critical Shortage", "High", ("Gujarat", "Rajkot"), "Gujarat - Rajkot", "Manufacturing", "CNC Machining", [2700, 3150, 3600, 4150, 4600], "Double CNC Tool Room shift capacity and subsidize MSME apprenticeship stipends."),
        ("Emerging Cluster (+61%): Green Hydrogen Operations in Coastal Gujarat", "Emerging Industry", "High", ("Gujarat", "Surat"), "Gujarat - Surat / Kutch", "Green", "Green Hydrogen Operations", [500, 780, 1120, 1510, 1900], "Establish dedicated Electrolyser Safety & Process Instrumentation curriculum with chemical institutes."),
        ("Cybersecurity & Cloud SOC Talent Gap in Bengaluru", "Rapid Skill Growth", "High", ("Karnataka", "Bengaluru"), "Karnataka - Bengaluru", "Digital", "Cybersecurity & SOC", [2400, 3050, 3750, 4400, 5100], "Partner with NASSCOM FutureSkills for 6-month SOC Tier-1 bootcamps for B.Sc/B.Tech graduates."),
        ("SMT & PCB Assembly Deficit in Chennai Corridor", "Critical Shortage", "Moderate", ("Tamil Nadu", "Chennai"), "Tamil Nadu - Chennai", "Technical", "SMT & PCB Assembly", [3100, 3700, 4400, 5100, 5800], "Add 600 apprentice seats in Sriperumbudur & Oragadam electronics clusters."),
    ]
    for title, atype, sev, loc_key, rlabel, scat, sname, trend, action in alerts_data:
        db.add(
            Alert(
                title=title,
                alert_type=atype,
                severity=sev,
                location_id=loc_map[loc_key].id,
                region_label=rlabel,
                skill_category=scat,
                skill_name=sname,
                trend_data_json=json.dumps(trend),
                recommended_action=action,
                is_resolved=False,
            )
        )

    # 11. Initial Audit Log
    db.add(
        AuditLog(
            user_id=admin_user.id if admin_user else None,
            user_email="admin@kaushalvision.in",
            role_name="super_admin",
            action="SYSTEM_SEED",
            resource="database",
            details="Initialized KaushalVision AI schema and seeded regional labour market demonstration dataset.",
            status="success",
        )
    )

    db.commit()
