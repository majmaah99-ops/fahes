"""Optional third-party *research-only* fundus benchmark inference.

The published APTOS experiment is not a clinical screening device. In
particular, its referable-grade sensitivity was only 32.8% on Messidor-2.
No identifiable patient image should be submitted to a public demo.

This adapter accepts only explicitly affirmed synthetic/non-personal test
fundus images. It does NOT alter medical symptom triage or claim diagnosis.
"""
from __future__ import annotations

import json
import secrets
import urllib.error
import urllib.request

from PIL import Image

PROVIDER_URL = "https://aptos-2019-diabetic-retinopathy.onrender.com/predict"
PROVIDER_NAME = "APTOS research demo / Senanur Çetin"
MODEL_SOURCE = "https://huggingface.co/senanurcetin/aptos-retinopathy-grader"
MAX_TEST_IMAGE_BYTES = 3 * 1024 * 1024

GRADE_DESCRIPTIONS = (
    "درجة 0 بحسب النموذج البحثي — لا تستبعد وجود مرض",
    "درجة 1 بحسب النموذج البحثي",
    "درجة 2 بحسب النموذج البحثي",
    "درجة 3 بحسب النموذج البحثي",
    "درجة 4 بحسب النموذج البحثي",
)


class ResearchInferenceError(Exception):
    """Temporary failure or unexpected response from the public benchmark."""


def _build_multipart(image: bytes, mimetype: str) -> tuple[bytes, str]:
    boundary = "fahes-" + secrets.token_hex(12)
    suffix = "png" if mimetype == "image/png" else "jpg"
    body = (
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="synthetic-fundus.{suffix}"\r\n'
            f"Content-Type: {mimetype}\r\n\r\n"
        ).encode("ascii")
        + image
        + f"\r\n--{boundary}--\r\n".encode("ascii")
    )
    return body, boundary


def run_research_grader(
    image: bytes,
    mimetype: str,
    *,
    timeout_seconds: float = 22,
) -> dict:
    """Call fixed HTTPS research endpoint, fail closed on service/schema errors.

    Must only be called after the API has verified synthetic-only consent
    and a user-declared fundus image. No real patient images.
    """
    if mimetype not in {"image/jpeg", "image/png"}:
        raise ValueError("يقبل النموذج البحثي فقط صور JPG أو PNG.")
    if not image or len(image) > MAX_TEST_IMAGE_BYTES:
        raise ValueError("حجم صورة الاختبار يجب أن يكون بين 1 بايت و3 ميجابايت.")

    payload, boundary = _build_multipart(image, mimetype)
    req = urllib.request.Request(
        PROVIDER_URL,
        data=payload,
        method="POST",
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "application/json",
            "User-Agent": "FAHES-synthetic-fundus-research/1.0",
        },
    )
    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            # Never forward even synthetic test images to a redirected host.
            return None

    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=timeout_seconds) as response:
            if response.geturl() != PROVIDER_URL or response.status != 200:
                raise ResearchInferenceError("لم يستجب الخادم البحثي بطريقة متوقعة.")
            raw = response.read(32 * 1024 + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ResearchInferenceError("النموذج البحثي الخارجي غير متاح الآن؛ لم يتم إنتاج تصنيف.") from exc

    if len(raw) > 32 * 1024:
        raise ResearchInferenceError("استجابة النموذج البحثي أكبر من الحد المسموح.")
    try:
        upstream = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ResearchInferenceError("تعذر قراءة نتيجة خدمة البحث.") from exc
    if not isinstance(upstream, dict):
        raise ResearchInferenceError("نتيجة النموذج البحثي غير متوافقة مع المخطط المتوقع.")

    grade = upstream.get("grade")
    if type(grade) is not int or grade not in range(5):
        raise ResearchInferenceError("أعاد النموذج درجة غير صالحة؛ لا يمكن عرض نتيجة.")
    raw_referable = upstream.get("referable")
    if type(raw_referable) is not bool or raw_referable != (grade >= 2):
        raise ResearchInferenceError("تعارضت مؤشرات النموذج؛ لم يتم اعتماد النتيجة.")

    return {
        "mode": "synthetic_images_research_only",
        "model_provider": PROVIDER_NAME,
        "model_source": MODEL_SOURCE,
        "research_grade": grade,
        "research_grade_label": GRADE_DESCRIPTIONS[grade],
        "research_referable_flag": raw_referable,
        "experimental_only": True,
        "clinical_diagnosis": None,
        "patient_referral_decision": None,
        "diabetes_diagnosis": None,
        "warn": (
            "تصنيف بحثي غير معتمد ولا يُستخدم لتشخيص السكري أو الشبكية أو استبعاد المرض. "
            "في اختبار خارجي منشور كانت حساسية اكتشاف الحالات المحالة 32.8% فقط. "
            "نتائج الصور الاصطناعية لا تثبت الدقة الطبية."
        ),
        "privacy": (
            "أُرسلت صورة الاختبار بناءً على موافقة صريحة إلى خدمة بحث خارجية "
            "قد تخضع لسياسة احتفاظ مستقلة. لا تستخدم صور مرضى أو بيانات شخصية."
        ),
    }
