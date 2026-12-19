import io
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from app.config import get_settings
from app.ml.nlp_extractor import nlp_extractor

settings = get_settings()

_rapid_ocr_instance = None


def _get_rapid_ocr():
    global _rapid_ocr_instance
    if _rapid_ocr_instance is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _rapid_ocr_instance = RapidOCR()
        except Exception:
            _rapid_ocr_instance = False
    return _rapid_ocr_instance if _rapid_ocr_instance is not False else None


def _preprocess_image_opencv(image_bytes: bytes) -> Tuple[np.ndarray, np.ndarray]:
    """Decode image, upscale small scans, denoise, and enhance contrast using OpenCV."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    h, w = img.shape[:2]
    if max(h, w) < 1000:
        scale = 1200.0 / max(h, w)
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    denoised = cv2.bilateralFilter(gray, 9, 75, 75)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)
    thresh = cv2.adaptiveThreshold(
        enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    return img, thresh


def _parse_certificate_fields(raw_text: str) -> Dict[str, Any]:
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in raw_text.splitlines() if ln.strip()]
    joined = "\n".join(lines)

    # Candidate Name heuristics
    candidate_name = ""
    name_patterns = [
        r"(?:this is to certify that|awarded to|certified that|name\s*[:\-])\s*([A-Z][a-zA-Z\.\s]{2,45})",
        r"(?:Mr\.|Ms\.|Mrs\.|Shri|Smt\.?)\s+([A-Z][a-zA-Z\.\s]{2,45})",
    ]
    for pat in name_patterns:
        m = re.search(pat, joined, re.IGNORECASE)
        if m:
            candidate_name = m.group(1).strip(" .,-:\n")
            break
    if not candidate_name and len(lines) >= 3:
        for ln in lines:
            if 2 <= len(ln.split()) <= 4 and ln.replace(" ", "").isalpha() and "certificate" not in ln.lower():
                candidate_name = ln
                break

    # Certificate Title
    certificate_title = ""
    for ln in lines:
        if any(k in ln.lower() for k in ["certificate", "diploma", "certification", "nsqf", "iti", "qualification"]):
            certificate_title = ln[:160]
            break
    if not certificate_title and lines:
        certificate_title = lines[0][:160]

    # Institution
    institution = ""
    for ln in lines:
        if any(k in ln.lower() for k in ["institute", "university", "iti", "nsdc", "academy", "council", "board", "skill", "college", "mission"]):
            institution = ln[:160]
            break

    # Course details
    course_details = ""
    course_m = re.search(
        r"(?:course|program|trade|module|training in|completed)\s*[:\-]?\s*([^\n]{5,140})",
        joined,
        re.IGNORECASE,
    )
    if course_m:
        course_details = course_m.group(1).strip()
    elif len(lines) >= 2:
        course_details = " | ".join(lines[1:4])[:200]

    # Relevant skills via NLP Extractor
    nlp_res = nlp_extractor.extract(joined)
    extracted_skills = [s["name"] for s in (nlp_res["technical_skills"] + nlp_res["soft_skills"])]

    return {
        "candidate_name": candidate_name or "Requires Manual Entry",
        "certificate_title": certificate_title or "Unclassified Skill Certificate",
        "institution": institution or "Requires Manual Verification",
        "course_details": course_details or "Extracted text attached for reviewer verification",
        "extracted_skills": extracted_skills,
        "qualifications": nlp_res["qualifications"],
    }


def process_document_ocr(image_bytes: bytes, filename: str) -> Dict[str, Any]:
    raw_text = ""
    engine_used = "OpenCV + RapidOCR"
    confidence = 0.0

    img, thresh = _preprocess_image_opencv(image_bytes)

    # 1. Try Tesseract if binary is explicitly configured or on PATH
    tesseract_attempted = False
    try:
        import pytesseract
        if settings.tesseract_cmd and os.path.exists(settings.tesseract_cmd):
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        tesseract_text = pytesseract.image_to_string(thresh)
        if tesseract_text and tesseract_text.strip():
            raw_text = tesseract_text.strip()
            engine_used = "OpenCV + Tesseract OCR"
            confidence = 0.86
            tesseract_attempted = True
    except Exception:
        pass

    # 2. RapidOCR (pure Python ONNX Runtime OCR) for reliable cross-platform Windows execution
    if not raw_text:
        ocr = _get_rapid_ocr()
        if ocr is not None:
            result, _ = ocr(img)
            if not result:
                result, _ = ocr(cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR))
            if result:
                texts = [item[1] for item in result if len(item) >= 2]
                confs = [float(item[2]) for item in result if len(item) >= 3]
                raw_text = "\n".join(texts)
                confidence = round(sum(confs) / max(1, len(confs)), 2) if confs else 0.82
                engine_used = "OpenCV + RapidOCR (ONNX)"
                if tesseract_attempted:
                    engine_used += " [Tesseract fallback]"

    if not raw_text:
        raw_text = (
            f"[No readable text lines detected in '{filename}'. "
            "Image may be blank, low-resolution, or non-textual. Please upload a clear scan or verify manually.]"
        )
        confidence = 0.0

    parsed = _parse_certificate_fields(raw_text)

    return {
        "filename": filename,
        "raw_text": raw_text,
        "engine_used": engine_used,
        "confidence": confidence,
        "candidate_name": parsed["candidate_name"],
        "certificate_title": parsed["certificate_title"],
        "institution": parsed["institution"],
        "course_details": parsed["course_details"],
        "extracted_skills": parsed["extracted_skills"],
        "verification_status": "pending_human_review",
        "responsible_ai_notice": (
            "Human-in-the-loop verification required: KaushalVision AI extracts text for administrative "
            "review only and NEVER automatically certifies practical trade competency from document images."
        ),
    }
