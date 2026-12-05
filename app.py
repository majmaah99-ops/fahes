"""FAHES Vercel entrypoint: FastAPI + Arabic mobile frontend.

The API analyses only technical image quality. It does NOT detect diabetes,
retinopathy, visual acuity or other diseases. Symptom guidance is separate.
"""
from __future__ import annotations

import json
from io import BytesIO

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from PIL import Image, ImageOps, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from eye_quality_pillow import assess_photo_quality_image
from lesion_candidates import analyze_visual_candidates, preview_as_data_url
from retina_research import (
    GRADE_DESCRIPTIONS,
    MAX_TEST_IMAGE_BYTES,
    MODEL_SOURCE,
    PROVIDER_NAME,
    ResearchInferenceError,
    run_research_grader,
)
from triage import triage
from triage_export import build_triage_bundle
from web_ui import PAGE

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 24_000_000
SUPPORTED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

app = FastAPI(
    title="FAHES - Non-Diagnostic Eye Photo Triage",
    version="1.2.0",
    description="Experimental technical photo check and symptom-based advice, not a medical device.",
)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def homepage():
    return HTMLResponse(PAGE, headers={"Cache-Control": "no-store"})


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "fahes", "diagnostic_model": False}


def _decode_image(raw: bytes) -> Image.Image:
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("حجم الصورة يتجاوز 4 ميجابايت. يُرجى ضغطها أو تصغيرها.")
    if not raw:
        raise ValueError("لم تُرسل صورة.")
    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in SUPPORTED_IMAGE_FORMATS:
                raise ValueError("الصيغة غير مدعومة؛ استخدم JPG أو PNG أو WebP.")
            if source.width * source.height > MAX_PIXELS:
                raise ValueError("أبعاد الصورة كبيرة جدًا (الحد الأقصى 24 مليون بكسل).")
            img = ImageOps.exif_transpose(source).convert("RGB")
            return img
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError("تعذّر قراءة الصورة؛ تأكد من أنها صورة سليمة.") from exc


@app.post("/api/screen")
async def screen(
    image_type: str = Form("external"),
    symptoms: str = Form("[]"),
    has_diabetes: bool = Form(False),
    age: str = Form(""),
    file: UploadFile | None = File(None),
):
    if image_type not in {"external", "fundus"}:
        raise HTTPException(status_code=422, detail="نوع الصورة غير مدعوم.")
    try:
        parsed = json.loads(symptoms)
        if not isinstance(parsed, list) or len(parsed) > 20 or not all(
            isinstance(value, str) for value in parsed
        ):
            raise ValueError("قائمة الأعراض غير صحيحة.")
        age_num = int(age.strip()) if age.strip() else None
        if age_num is not None and not (1 <= age_num <= 120):
            raise ValueError("العمر يجب أن يكون بين 1 و120 سنة.")
        if file is not None:
            raw = await file.read(MAX_IMAGE_BYTES + 1)
            img = _decode_image(raw)
            quality = assess_photo_quality_image(img, image_type)
        else:
            quality = None
        result = triage(
            parsed, has_diabetes=has_diabetes, image_type=image_type,
            image_quality_ok=bool(quality and quality["ok"])
        )
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        if file is not None:
            await file.close()

    bundle = build_triage_bundle(result, quality, age=age_num, symptoms=parsed)
    return {
        "triage": result,
        "quality": quality,
        "analysis_basis": {
            "triage_from": "self_reported_symptoms_and_history",
            "image_assessment": "technical_quality_only" if quality is not None else "not_performed",
            "disease_classification_available": False,
            "medical_vision_model_used": False,
        },
        "fhir": bundle,
        "notice": "نموذج بحثي غير تشخيصي؛ لا يقيس السكري أو قوة النظر ولا يفحص الشبكية.",
    }


@app.get("/api/research/model-info")
def experimental_model_info():
    return {
        "model": PROVIDER_NAME,
        "source": MODEL_SOURCE,
        "available_modes": ["fundus_synthetic_images_only"],
        "remote_service_health_checked": False,
        "requires_explicit_external_transfer_consent": True,
        "grades": list(GRADE_DESCRIPTIONS),
        "not_approved_for_clinical_screening": True,
        "clinical_performance_warning": "حساسية الحالات المحالة على Messidor-2 في التقرير البحثي: 32.8%.",
    }


@app.post("/api/research/fundus")
async def experimental_fundus_inference(
    image_type: str = Form("fundus"),
    synthetic_test_only: bool = Form(False),
    external_transfer_consent: bool = Form(False),
    file: UploadFile | None = File(None),
):
    """Research-only fundus grading; never incorporated into medical triage.

    This public third-party benchmark must not receive real patient images.
    A client must actively acknowledge BOTH the synthetic-only restriction and
    transfer to the external research provider for EACH request.
    """
    if image_type != "fundus":
        raise HTTPException(
            status_code=422,
            detail="هذا النموذج البحثي مخصص لصور قاع العين فقط؛ لا يحلل ظاهر العين بكاميرا الجوال.",
        )
    if not synthetic_test_only or not external_transfer_consent:
        raise HTTPException(
            status_code=403,
            detail="يلزم تأكيد أن الصورة اصطناعية أو تجريبية بلا معلومات شخصية، والموافقة على إرسالها إلى مزود بحث خارجي.",
        )
    if file is None:
        raise HTTPException(status_code=422, detail="أرفق صورة اختبار لقاع العين.")
    try:
        if file.content_type not in {"image/jpeg", "image/png"}:
            raise HTTPException(status_code=422, detail="يرجى استخدام صورة اختبار JPG أو PNG.")
        raw = await file.read(MAX_TEST_IMAGE_BYTES + 1)
        if len(raw) > MAX_TEST_IMAGE_BYTES:
            raise HTTPException(status_code=422, detail="يجب ألا يتجاوز حجم صورة الاختبار 3 ميجابايت.")
        try:
            image = _decode_image(raw)
            if min(image.size) < 320:
                raise ValueError("دقة صورة قاع العين منخفضة.")
            photo_quality = assess_photo_quality_image(image, "fundus")
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if not photo_quality["ok"]:
            raise HTTPException(
                status_code=422,
                detail="تعذّر التقييم البحثي بسبب جودة الصورة: " + "؛ ".join(photo_quality["warnings"]),
            )
        try:
            result = await run_in_threadpool(run_research_grader, raw, file.content_type)
        except (ResearchInferenceError, ValueError) as exc:
            raise HTTPException(
                status_code=503,
                detail=str(exc),
            ) from exc
        return {
            "research_model": result,
            "technical_image_quality": photo_quality,
            "independent_symptom_triage": True,
            "note": "هذه نتيجة بحثية على صورة اختبار، وليست كشفًا معتمدًا أو تشخيصًا للسكري.",
        }
    finally:
        await file.close()


@app.post("/api/research/visual-candidates")
async def visual_candidate_explorer(
    image_type: str = Form("fundus"),
    research_acknowledgement: bool = Form(False),
    file: UploadFile | None = File(None),
):
    """On-server, rule-based visual region highlighting; NOT lesion detection.

    No external AI vendor is called by this route. The image is processed
    transiently in memory. Results are explicitly NOT a medical test.
    """
    if image_type != "fundus":
        raise HTTPException(
            status_code=422,
            detail="يستقبل هذا المسار صور قاع العين فقط؛ صورة مقدمة العين ليست صورة للشبكية.",
        )
    if not research_acknowledgement:
        raise HTTPException(
            status_code=403,
            detail="يلزم تأكيد أن هذه تجربة بصرية بحثية لا تُستخدم للتشخيص أو لاستبعاد أي مرض.",
        )
    if file is None:
        raise HTTPException(status_code=422, detail="يرجى رفع صورة قاع عين تجريبية.")
    try:
        if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise HTTPException(status_code=422, detail="يرجى استخدام JPG أو PNG أو WebP.")
        data = await file.read(MAX_IMAGE_BYTES + 1)
        try:
            photo = _decode_image(data)
            quality = assess_photo_quality_image(photo, "fundus")
            if not quality["ok"]:
                raise HTTPException(
                    status_code=422,
                    detail="جودة الصورة لا تستوفي العتبات التجريبية: " + "؛ ".join(quality["warnings"]),
                )
            region_report, annotated, _ = await run_in_threadpool(analyze_visual_candidates, photo)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "visual_analysis": region_report,
            "annotated_preview": preview_as_data_url(annotated),
            "technical_quality": quality,
            "trained_lesion_model_available": False,
            "disclaimer": (
                "المناطق المعروضة ليست آفات مشخصة. العلامات قد تكون أوعية طبيعية "
                "أو انعكاسات أو أخطاء تصوير، وقد لا تُظهر علامات مرض حقيقي. "
                "لا يمكن تشخيص السكري أو استبعاد اعتلال الشبكية من هذه النتيجة."
            ),
        }
    finally:
        await file.close()
