"""Self-contained, Arabic responsive frontend for the Vercel FastAPI app.

All UI interactions call /api/screen and use the same Python triage/quality
engines as the Streamlit version. No external JS, fonts or third-party APIs.
"""

PAGE = r'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#0b2739">
  <meta name="description" content="فاحص: نموذج تجريبي لقياس جودة صورة العين وفرز الأعراض، لا يقدم تشخيصًا طبيًا.">
  <title>فاحص | تصوير العين وفرز الأعراض</title>
  <style>
  :root{--ink:#142e41;--muted:#607587;--blue:#127c9c;--line:#dbe7ed;--bg:#f4f8fa;--white:#fff}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:"Segoe UI",Tahoma,Arial,sans-serif;line-height:1.7}
  button,input,select{font:inherit} button{cursor:pointer}
  .wrap{max-width:1120px;margin:auto;padding:0 20px}
  .head{background:#fff;border-bottom:1px solid #e1eaf0;box-shadow:0 3px 22px #12344d08}
  .head-inner{min-height:72px;display:flex;align-items:center;justify-content:space-between;gap:16px}
  .brand{display:flex;align-items:center;gap:12px;font-size:22px;font-weight:850}
  .logo{width:43px;height:43px;display:grid;place-items:center;background:#0e748f;color:#fff;border-radius:14px}
  .brand small{font-size:12px;background:#dff3f8;padding:4px 8px;border-radius:999px;color:#085e7b;font-weight:700}
  .head-note{font-size:13px;color:#5e7181}
  .hero{margin:30px 0 20px;padding:34px;border-radius:22px;color:#fff;background:radial-gradient(circle at 7% 80%,#177a89 0%,transparent 36%),linear-gradient(115deg,#0e556f,#0c2c42 70%);position:relative;overflow:hidden}
  .hero h1{font-size:clamp(25px,3vw,36px);margin:10px 0 7px;max-width:800px;line-height:1.4}
  .hero p{color:#d1e6ed;max-width:785px;margin:0;font-size:15px}
  .eyebrow{display:inline-block;font-size:12px;border:1px solid #ffffff62;border-radius:100px;padding:3px 13px;color:#e4f6ff}
  .notice{padding:15px 18px;border:1px solid #f2d197;border-radius:15px;background:#fff9ec;color:#785018;margin-bottom:22px;font-size:14px}
  .layout{display:grid;grid-template-columns:1.12fr 1fr;gap:20px;align-items:start}
  .card{background:#fff;border:1px solid var(--line);border-radius:19px;padding:24px;box-shadow:0 6px 26px #193b5108}
  .card h2{font-size:20px;margin:0 0 3px}
  .card .subtitle{font-size:13px;color:var(--muted);margin:0 0 22px}
  .step{display:inline-grid;place-items:center;width:31px;height:31px;border-radius:50%;background:#087a9a;color:#fff;font-size:14px;margin-left:8px}
  label.group-label{font-size:14px;display:block;font-weight:750;margin-bottom:9px}
  select,input[type=number]{width:100%;border:1px solid #cbdbe5;border-radius:11px;background:#fbfdff;padding:11px;color:var(--ink)}
  .choice-grid{display:grid;grid-template-columns:1fr 1fr;gap:9px}
  .choice{display:flex;gap:9px;align-items:center;min-height:55px;border:1px solid #d7e5e9;border-radius:12px;padding:9px 12px;background:#f8fbfc;font-size:13px;font-weight:650;cursor:pointer}
  .choice:has(input:checked){border-color:#0885a2;background:#eaf8fc;box-shadow:0 0 0 1px #0885a22d}
  .choice input{accent-color:#087d9d}
  .tools{display:flex;gap:10px;flex-wrap:wrap;margin:15px 0}
  .btn{border:1px solid #bbd1dc;background:#fff;color:#1b5268;border-radius:11px;padding:10px 16px;font-weight:750;display:inline-flex;align-items:center;justify-content:center;gap:7px}
  .btn:hover{background:#ecf7fa}
  .btn.primary{border-color:#087b99;background:#087b99;color:white}
  .btn.primary:hover{background:#086c88}
  .btn.dark{background:#122f44;color:white;border-color:#122f44}
  .btn:disabled{opacity:.55;cursor:not-allowed}
  .hidden{display:none!important}
  .preview{background:#f5f9fa;border:1px dashed #bbd1db;border-radius:15px;min-height:260px;display:grid;place-items:center;overflow:hidden;text-align:center;color:#678090}
  .preview img,.preview video{width:100%;height:290px;object-fit:contain;background:#0d283a}
  .preview-empty{padding:25px}
  .preview-empty svg{opacity:.6}
  .camera-actions{display:flex;justify-content:center;gap:10px;margin-top:12px;flex-wrap:wrap}
  .hint{color:#6a7f8f;font-size:12px;line-height:1.7;margin:8px 0}
  .section{border-top:1px solid #e8eff2;padding-top:17px;margin-top:18px}
  .symptoms{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:9px}
  .symptom{display:flex;align-items:start;gap:8px;padding:11px;border:1px solid #e0e8ed;border-radius:12px;background:#fbfcfd;font-size:12.5px;cursor:pointer}
  .symptom:has(input:checked){border-color:#3889a0;background:#edf8fb}
  .symptom input{margin:5px 0 0;accent-color:#067d9d}
  .submit{display:block;width:100%;border:0;background:linear-gradient(90deg,#0d8b95,#086884);color:white;font-weight:800;border-radius:12px;padding:14px;margin-top:20px;font-size:16px}
  .submit:hover{filter:brightness(.94)}.submit:disabled{opacity:.5}
  .progress{height:4px;background:linear-gradient(90deg,#1cb8a9,#1684b9);border-radius:10px;margin-top:10px;animation:pulse 1.2s infinite alternate}
  @keyframes pulse{from{opacity:.3}to{opacity:1}}
  .feedback{margin-top:14px;font-size:14px;line-height:1.8}
  .feedback.error{background:#fff0f0;border:1px solid #f1b9b9;color:#a02733;padding:12px;border-radius:11px}
  .result{margin:22px 0 40px}
  .result-header{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap;margin-bottom:14px}
  .result-header h2{margin:0;font-size:22px}
  .risk{border-radius:15px;padding:21px 23px;background:#e6f4fc;border:1px solid #9acae2;margin:0 0 16px}
  .risk.urgent{background:#fff0ed;border-color:#e6a79e;color:#8b302c}
  .risk.appointment{background:#fff8e8;border-color:#e9cb92;color:#785017}
  .risk.informational{background:#eaf7f9;border-color:#b4dce4;color:#165a71}
  .risk h3{margin:0 0 7px;font-size:20px}
  .risk p{margin:0}
  .detail-grid{display:grid;grid-template-columns:1fr 1fr;gap:13px}
  .detail{background:#f8fbfc;border:1px solid #e2ebee;padding:15px;border-radius:12px}
  .detail b{display:block;font-size:14px;margin-bottom:6px}
  .detail p{margin:0;color:#4e697b;font-size:13px}
  .separation{border-right:4px solid #16778f;border-radius:10px;background:#eff7fa;padding:12px 15px;margin:0 0 17px;font-size:14px}
  .separation strong{color:#135269}
  .separation p{margin:4px 0 0}
  .quality-stats{padding:0;margin:7px 0 0;list-style:none;font-variant-numeric:tabular-nums}
  .research-panel{margin:20px 0;padding:24px}
  .research-explain{border:1px solid #bad7e1;background:#f1f9fc;border-radius:12px;padding:12px 15px;font-size:14px;margin:14px 0}
  .research-label{display:flex;gap:9px;align-items:flex-start;margin:12px 0;padding:10px;border-radius:11px;background:#f8fbfc;border:1px solid #dae7ec;font-size:13px}
  .research-label input{margin-top:6px;accent-color:#127c9c}
  .research-run{border:0;border-radius:12px;padding:12px 20px;background:#0c5877;color:white;font-weight:800;min-height:48px}
  .research-run:disabled{opacity:.5;cursor:not-allowed}
  .research-output{border:1px solid #e1d2a0;background:#fff9e9;border-radius:13px;margin-top:17px;padding:16px}
  .research-output h3{font-size:18px;margin:0 0 8px}
  .research-output p{margin:5px 0;font-size:14px}
  .research-error{color:#9c3034;background:#fff0f0;border:1px solid #efb3b3;padding:12px;border-radius:11px;font-size:14px;margin-top:10px}
  .visual-panel{margin:18px 0 35px;padding:24px}
  .visual-legend{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0}
  .visual-legend span{padding:5px 10px;border-radius:50px;font-size:12px;font-weight:650;border:1px solid #e0e9ed}
  .visual-legend .dark{background:#d3faff;color:#07596c}
  .visual-legend .bright{background:#fff5c5;color:#806107}
  .visual-preview{display:block;width:100%;max-width:620px;max-height:610px;object-fit:contain;margin:12px auto;border:1px solid #d6e1e6;border-radius:13px;background:#112e3c}
  .visual-feedback{margin:12px 0;padding:12px;border-radius:12px;border:1px solid #e8b4ad;background:#fff0ef;color:#90312b;font-size:13px}
  .quality-stats li{margin:5px 0}
  details.faq{border:1px solid #d4e5eb;border-radius:12px;padding:10px 14px;margin:16px 0;background:#f9fcfd}
  details.faq summary{cursor:pointer;font-weight:800}
  details.faq p{font-size:13px;color:#4e6577;margin:8px 0 0}
  .tags{margin-top:8px;padding:0 18px}
  .tags li{margin-bottom:5px}
  .footer{padding:30px 10px;color:#758696;text-align:center;font-size:12px}
  @media(max-width:790px){.layout,.detail-grid{grid-template-columns:1fr}.card{padding:18px}.hero{padding:25px 20px}.head-note{display:none}}
  @media(max-width:510px){.symptoms{grid-template-columns:1fr}.choice-grid{grid-template-columns:1fr}.brand{font-size:19px}.brand small{font-size:10px}.tools .btn{flex:1}}
  @media print{body{background:white}.head,.hero,.notice,.layout,.footer,.actions,.head-note{display:none!important}.result{margin:0;padding:0}.result .card{border:0;box-shadow:none}.result-header{margin:0 0 12px}.btn{display:none!important}}
  </style>
</head>
<body>
<header class="head"><div class="wrap head-inner">
 <div class="brand"><span class="logo" aria-hidden="true">
 <svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M2.2 12s3.6-6.5 9.8-6.5 9.8 6.5 9.8 6.5-3.6 6.5-9.8 6.5S2.2 12 2.2 12Z"/><circle cx="12" cy="12" r="3.2"/></svg>
 </span> فاحص <small>FAHES • نسخة تجريبية</small></div>
 <div class="head-note">فرز الأعراض • جودة الصورة التقنية • تقرير أولي</div>
</div></header>
<main class="wrap">
 <section class="hero">
  <span class="eyebrow">تطبيق عربي متوافق مع الهاتف — لا يحتاج إلى أجهزة عيادات</span>
  <h1>صورة العين، بداية أوضح للمتابعة</h1>
  <p>التقط صورة للجزء الخارجي من العين أو ارفع صورة لقاع العين، وتعرف على جودة الصورة التقنية. أجب عن أسئلة الأعراض للحصول على توجيه أولي، وليس تشخيصًا طبيًا.</p>
 </section>
 <div class="notice"><strong>تنبيه طبي:</strong> لا يقيس هذا التطبيق قوة النظر أو السكر التراكمي، ولا يشخّص اعتلال الشبكية. أعراض مثل فقدان النظر المفاجئ، الألم الشديد، أو ظهور ستار على الرؤية تستدعي رعاية عاجلة دون انتظار التصوير.</div>
 <div class="layout">
 <section class="card" aria-labelledby="photo-title">
  <h2 id="photo-title"><span class="step">١</span> تصوير العين</h2>
  <p class="subtitle">فحص تقني للإضاءة والوضوح فقط، دون استنتاج وجود مرض.</p>
  <label class="group-label">ما نوع الصورة؟</label>
  <div class="choice-grid">
   <label class="choice"><input type="radio" name="image_type" value="external" checked> مقدمة العين (كاميرا الجوال)</label>
   <label class="choice"><input type="radio" name="image_type" value="fundus"> قاع العين (بملحق بصري)</label>
  </div>
  <p id="type-hint" class="hint">كاميرا الهاتف العادية لا تُظهر الشبكية. يرجى تصوير مقدمة العين بإضاءة طبيعية.</p>
  <div class="tools">
   <label class="btn" for="upload">⬆ رفع صورة</label>
   <input id="upload" class="hidden" type="file" accept="image/jpeg,image/png,image/webp">
   <button id="camera-start" class="btn primary" type="button">◉ فتح الكاميرا</button>
   <button id="photo-clear" class="btn hidden" type="button">مسح الصورة</button>
  </div>
  <div class="preview" id="preview">
   <div class="preview-empty" id="preview-empty">
    <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="#638b9b" stroke-width="1.2"><rect x="2" y="4" width="20" height="16" rx="3"/><circle cx="8" cy="9" r="2"/><path d="m3 18 6-6 4 4 3-3 5 5"/></svg>
    <div>لم تُرفق صورة بعد</div>
    <small>يمكن إجراء استبيان الأعراض دون صورة</small>
   </div>
   <img id="preview-img" alt="معاينة الصورة" class="hidden">
   <video id="camera-video" autoplay playsinline muted class="hidden"></video>
  </div>
  <div id="camera-actions" class="camera-actions hidden">
   <button class="btn primary" id="capture" type="button">التقاط الآن</button>
   <button class="btn" id="camera-stop" type="button">إلغاء الكاميرا</button>
  </div>
  <p class="hint">الصور تُرسل إلى خادم التطبيق مؤقتًا لفحص الجودة ولا تُحفظ في قاعدة بيانات. الصور الأكبر من 4 ميجابايت تُصغّر في المتصفح لتوافق حد Vercel، وقد تتغير مؤشرات جودة الصورة بسبب الضغط.</p>
 </section>
 <section class="card" aria-labelledby="symptoms-title">
  <h2 id="symptoms-title"><span class="step">٢</span> استبيان الأعراض</h2>
  <p class="subtitle">تحدد هذه الإجابات أولوية التوجيه، بغض النظر عن نجاح الصورة.</p>
  <label class="group-label">حدد ما ينطبق عليك (اختياري)</label>
  <div class="symptoms" id="symptoms">
    <label class="symptom"><input type="checkbox" value="sudden_loss"> فقدان أو انخفاض مفاجئ في النظر</label>
    <label class="symptom"><input type="checkbox" value="severe_pain"> ألم شديد في العين</label>
    <label class="symptom"><input type="checkbox" value="curtain"> ستار أو ظل جديد على الرؤية</label>
    <label class="symptom"><input type="checkbox" value="chemical"> تعرض العين لمادة كيميائية</label>
    <label class="symptom"><input type="checkbox" value="trauma"> إصابة مباشرة في العين</label>
    <label class="symptom"><input type="checkbox" value="flashes_floaters"> ومضات أو عوائم مفاجئة</label>
    <label class="symptom"><input type="checkbox" value="blur"> تشوش مستمر أو متكرر</label>
    <label class="symptom"><input type="checkbox" value="redness"> احمرار أو انزعاج مستمر</label>
    <label class="symptom"><input type="checkbox" value="thirst"> عطش زائد وتبول متكرر</label>
  </div>
  <div class="section">
   <label class="group-label" for="diabetes">هل شُخّصت سابقًا بالسكري؟</label>
   <select id="diabetes"><option value="unknown">لا أرغب بالإجابة</option><option value="yes">نعم</option><option value="no">لا</option></select>
  </div>
  <div class="section">
   <label class="group-label" for="age">العمر (اختياري)</label>
   <input id="age" type="number" min="1" max="120" placeholder="مثال: 42" inputmode="numeric">
  </div>
  <button class="submit" id="submit" type="button">إجراء الفرز الأولي</button>
  <div class="progress hidden" id="progress"></div>
  <p id="feedback" class="feedback hidden" role="alert" aria-live="polite"></p>
 </section>
 </div>
 <section class="card research-panel" id="research-panel" aria-labelledby="research-title">
  <h2 id="research-title">٣ — تحليل بحثي لمؤشرات اعتلال الشبكية السكري (صور اختبار فقط)</h2>
  <p class="subtitle">مسار منفصل عن فرز الأعراض، يستخدم نموذجًا بحثيًا حقيقيًا مدربًا على صور قاع العين، لكنه غير معتمد للكشف الطبي أو تشخيص السكري.</p>
  <div class="research-explain">
   <strong>المدخل الصحيح:</strong> اختر «قاع العين» في القسم الأول وارفع صورة شبكية تجريبية بصيغة JPG أو PNG. تصوير ظاهر العين بكاميرا الهاتف العادية غير كافٍ. يتطلب تصوير الشبكية ملحقًا بصريًا أو كاميرا قاع عين.
  </div>
  <p class="hint">المصدر: نموذج APTOS البحثي المفتوح من Senanur Çetin. أظهر في أحد الاختبارات الخارجية حساسية 32.8% فقط للحالات التي تستدعي الإحالة؛ قد يفوّت حالات مرضية، ولذلك لا يجوز استخدامه لطمأنة المرضى أو لاتخاذ قرار صحي.
  <a href="https://huggingface.co/senanurcetin/aptos-retinopathy-grader" target="_blank" rel="noopener noreferrer">بطاقة النموذج والأداء</a></p>
  <label class="research-label"><input type="checkbox" id="research-synthetic">أؤكد أن الصورة المرفوعة صورة اختبار اصطناعية أو غير شخصية، وليست صورة مريض أو صورة طبية تُستخدم في اتخاذ قرار علاجي.</label>
  <label class="research-label"><input type="checkbox" id="research-transfer">أوافق على إرسال صورة الاختبار فقط إلى خدمة نموذج بحثي خارجية، وأدرك أن لها سياسة معالجة مستقلة وأنها قد لا تكون متاحة دائمًا.</label>
  <button class="research-run" id="research-run" type="button">تجربة نموذج الشبكية البحثي</button>
  <p class="hint">لا تُرسل الصور إلى المزود البحثي عند استخدام زر «إجراء الفرز الأولي». يحدث الإرسال فقط بعد اختيار الموافقتين والضغط على زر التجربة البحثية.</p>
  <div id="research-feedback" class="hidden research-error" role="alert" aria-live="polite"></div>
  <div id="research-result" class="research-output hidden" aria-live="polite">
   <h3>تصنيف الصورة البحثي — غير معتمد طبيًا</h3>
   <p id="research-grade"></p>
   <p id="research-warning"></p>
   <p id="research-privacy"></p>
  </div>
 </section>
 <section class="card visual-panel" id="visual-panel" aria-labelledby="visual-title">
  <h2 id="visual-title">٤ — استكشاف مناطق بصرية مرشحة في صورة الشبكية</h2>
  <p class="subtitle">تحديد تجريبي مستقل لمواضع ذات تباين داكن أو فاتح. هذه <strong>قواعد معالجة صور غير مدرّبة</strong> وليست نموذج ذكاء اصطناعي لكشف الآفات أو أداة لتشخيص الأمراض.</p>
  <p class="hint">تُرسم دوائر <strong>سماوية</strong> حول بعض البقع الداكنة الصغيرة، ودوائر <strong>صفراء</strong> حول بعض المناطق الفاتحة. قد تشمل أوعية طبيعية أو انعكاسات وقد تفوّت آفات حقيقية. عدد الدوائر ليس درجة خطورة.</p>
  <p class="hint">تُعالَج الصورة على خادم فاحص ولا تُرسل إلى خدمة النموذج الخارجي عند استخدام هذا القسم. لا تستخدم النتائج لتطمين مريض أو اتخاذ قرار طبي.</p>
  <label class="research-label"><input type="checkbox" id="visual-ack">أفهم أن الدوائر تمثل مناطق شكلية مرشحة فقط وليست آفات مثبتة، وأن هذه تجربة بحثية لا تصلح للتشخيص أو استبعاد المرض.</label>
  <button class="research-run" id="visual-run" type="button">عرض المناطق المرشحة على صورة الشبكية</button>
  <div id="visual-feedback" class="visual-feedback hidden" role="alert" aria-live="polite"></div>
  <div id="visual-result" class="research-output hidden" aria-live="polite">
   <h3>خريطة استكشاف المناطق البصرية — غير تشخيصية</h3>
   <div class="visual-legend"><span class="dark">● سماوي: بقع داكنة الشكل</span><span class="bright">● أصفر: بقع فاتحة الشكل</span></div>
   <p id="visual-counts"></p>
   <img id="visual-image" alt="صورة قاع العين مع دوائر لمناطق التباين التجريبية، لا تُشير إلى تشخيص" class="visual-preview">
   <p id="visual-warning"></p>
   <button class="btn" type="button" id="visual-download">حفظ صورة المناطق التجريبية</button>
  </div>
 </section>
 <section class="result hidden" id="result" aria-live="polite">
 <div class="card">
  <div class="result-header">
   <h2><span class="step">٥</span> نتيجة فرز الأعراض</h2>
   <div class="actions">
    <button class="btn dark" type="button" id="print">طباعة / حفظ PDF</button>
    <button class="btn" type="button" id="download-md">تنزيل التقرير</button>
    <button class="btn" type="button" id="download-fhir">تنزيل FHIR JSON</button>
   </div>
  </div>
  <div class="separation">
   <strong>مهم: هذه النتيجة من استبيان الأعراض، وليست من تحليل أمراض العين في الصورة.</strong>
   <p>قد تظهر أولوية التوجيه نفسها لصور عيون مختلفة عند تقديم إجابات متطابقة. التحليل البحثي للشبكية — إن طُلب صراحة — منفصل عن هذا القرار، ولا يثبت أن العين «سليمة» أو «مريضة».</p>
  </div>
  <div id="risk" class="risk"><h3 id="risk-title"></h3><p id="risk-action"></p></div>
  <div class="detail-grid">
   <div class="detail"><b>نتيجة الصورة: جودة تقنية فقط — لا يوجد تشخيص</b><p id="quality-text"></p><ul class="quality-stats" id="quality-stats"></ul></div>
   <div class="detail"><b>المعلومات المُبلّغ عنها</b><ul class="tags" id="reasons"></ul></div>
  </div>
  <details class="faq"><summary>لماذا لم تختلف نتيجة العين السليمة وغير السليمة؟</summary><p>يعتمد التوجيه على الأعراض والتاريخ المُبلَّغ عنهما. تتغير مؤشرات جودة الصورة وفق الإضاءة والتركيز والدقة، لكنها لا تكشف سلامة العين أو اعتلال الشبكية أو السكري. يحتاج الكشف الطبي إلى نموذج متخصص متحقق منه وبيانات تصوير مناسبة ومراجعة سريرية.</p></details>
  <p class="hint" id="eye-note"></p>
  <p class="hint"><strong>إخلاء مسؤولية:</strong> النتيجة توجيه عام مبني على الإجابات، وليست إثباتًا لسلامة العين أو تقرير إحالة صادرًا عن منشأة صحية.</p>
 </div></section>
 <footer class="footer">فاحص FAHES — نموذج بحثي أولي غير معتمد للاستخدام السريري. لا تحفظ الخدمة الصورة أو سجلات الفحوص في قاعدة بيانات.</footer>
</main>
<script>
(function(){
"use strict";
const $=id=>document.getElementById(id);
let currentFile=null,stream=null,previewURL=null,last=null;
function feedback(message,isError=true){
 const box=$("feedback");box.textContent=message;box.className="feedback"+(isError?" error":"");
}
function stopCamera(){
 if(stream){stream.getTracks().forEach(t=>t.stop());stream=null;}
 $("camera-video").srcObject=null;$("camera-video").classList.add("hidden");
 $("camera-actions").classList.add("hidden");
}
function invalidateResult(){
 last=null;
 $("result").classList.add("hidden");
 $("research-result").classList.add("hidden");
 $("research-feedback").classList.add("hidden");
 $("research-synthetic").checked=false;
 $("research-transfer").checked=false;
 $("visual-ack").checked=false;
 $("visual-result").classList.add("hidden");
 $("visual-feedback").classList.add("hidden");
 $("visual-image").removeAttribute("src");
}
function showPreview(file){
 invalidateResult();
 if(previewURL)URL.revokeObjectURL(previewURL);
 currentFile=file;previewURL=URL.createObjectURL(file);
 $("preview-img").src=previewURL;$("preview-img").classList.remove("hidden");
 $("preview-empty").classList.add("hidden");$("photo-clear").classList.remove("hidden");
}
// Vercel Functions reject request bodies above 4.5 MB. Resize oversized
// images in the browser without sending the original or storing it remotely.
// The result is only used for experimental *technical* quality screening.
async function prepareForUpload(file){
 const maxBytes=4*1024*1024;
 if(file.size<=maxBytes)return file;
 let bitmap;
 try{bitmap=await createImageBitmap(file);}
 catch(e){throw Error("تعذرت معالجة الصورة الكبيرة؛ اختر نسخة JPG أصغر من 4 ميجابايت.");}
 try{
  let limit=1600,quality=0.82,compressed=null;
  for(let attempt=0;attempt<5;attempt++){
   const scale=Math.min(1,limit/Math.max(bitmap.width,bitmap.height));
   const canvas=document.createElement("canvas");
   canvas.width=Math.max(1,Math.round(bitmap.width*scale));
   canvas.height=Math.max(1,Math.round(bitmap.height*scale));
   canvas.getContext("2d").drawImage(bitmap,0,0,canvas.width,canvas.height);
   compressed=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",quality));
   if(compressed && compressed.size<=maxBytes){
    return new File([compressed],"eye-upload-compressed.jpg",{type:"image/jpeg"});
   }
   quality=Math.max(0.5,quality-0.09);limit=Math.max(900,Math.round(limit*0.82));
  }
  throw Error("تعذّر تصغير الصورة إلى حجم مناسب لـVercel؛ اختر صورة أصغر.");
 }finally{bitmap.close?.();}
}
$("upload").addEventListener("change",e=>{
 const file=e.target.files?.[0];if(!file)return;
 if(!["image/jpeg","image/png","image/webp"].includes(file.type)){feedback("يرجى اختيار صورة JPG أو PNG أو WebP.");return;}
 if(file.size>10485760){feedback("الصورة أكبر من 10 ميجابايت.");return;}
 stopCamera();showPreview(file);$("feedback").classList.add("hidden");
});
$("camera-start").addEventListener("click",async()=>{
 if(!navigator.mediaDevices?.getUserMedia){feedback("الكاميرا تحتاج إلى متصفح يدعمها واتصال HTTPS. يمكنك رفع صورة بدلًا منها.");return;}
 stopCamera();
 try{
  stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"user",width:{ideal:1280}},audio:false});
  $("preview-img").classList.add("hidden");$("preview-empty").classList.add("hidden");
  $("camera-video").srcObject=stream;$("camera-video").classList.remove("hidden");
  $("camera-actions").classList.remove("hidden");$("feedback").classList.add("hidden");
 }catch(e){feedback("تعذر فتح الكاميرا؛ اسمح للمتصفح بالوصول إليها أو استخدم رفع الصورة.");}
});
$("capture").addEventListener("click",()=>{
 const video=$("camera-video");if(!video.videoWidth){feedback("الكاميرا لم تبدأ بعد.");return;}
 const canvas=document.createElement("canvas");canvas.width=video.videoWidth;canvas.height=video.videoHeight;
 canvas.getContext("2d").drawImage(video,0,0);
 canvas.toBlob(blob=>{
  if(!blob){feedback("فشل التقاط الصورة.");return;}
  const f=new File([blob],"eye-camera.jpg",{type:"image/jpeg"});
  stopCamera();showPreview(f);
 },"image/jpeg",0.9);
});
$("camera-stop").addEventListener("click",()=>{
 stopCamera();
 if(currentFile){$("preview-img").classList.remove("hidden");}
 else{$("preview-empty").classList.remove("hidden");}
});
$("photo-clear").addEventListener("click",()=>{
 stopCamera();currentFile=null;$("upload").value="";
 if(previewURL)URL.revokeObjectURL(previewURL);previewURL=null;
 $("preview-img").removeAttribute("src");$("preview-img").classList.add("hidden");
 $("preview-empty").classList.remove("hidden");$("photo-clear").classList.add("hidden");
 invalidateResult();
});
document.querySelectorAll('#symptoms input, input[name="image_type"]').forEach(el=>el.addEventListener("change",invalidateResult));
$("diabetes").addEventListener("change",invalidateResult);
$("age").addEventListener("input",invalidateResult);
document.querySelectorAll('input[name="image_type"]').forEach(el=>el.addEventListener("change",()=>{
 $("type-hint").textContent=document.querySelector('input[name="image_type"]:checked').value==="external"?
 "كاميرا الهاتف العادية لا تُظهر الشبكية. يرجى تصوير مقدمة العين بإضاءة طبيعية.":
 "صور قاع العين تحتاج إلى كاميرا أو ملحق بصري مناسب. لن يقوم النموذج بتشخيص الشبكية.";
}));
$("submit").addEventListener("click",async()=>{
 const age=$("age").value.trim();
 if(age && (!Number.isInteger(Number(age)) || Number(age)<1 || Number(age)>120)){feedback("أدخل عمرًا صحيحًا بين 1 و120، أو اتركه فارغًا.");return;}
 const form=new FormData();
 form.append("image_type",document.querySelector('input[name="image_type"]:checked').value);
 form.append("symptoms",JSON.stringify(Array.from(document.querySelectorAll('#symptoms input:checked')).map(el=>el.value)));
 form.append("has_diabetes",String($("diabetes").value==="yes"));form.append("age",age);
 $("submit").disabled=true;$("progress").classList.remove("hidden");$("feedback").classList.add("hidden");
 try{
  if(currentFile){
   const resized=await prepareForUpload(currentFile);
   form.append("file",resized,resized.name);
  }
  const response=await fetch("/api/screen",{method:"POST",body:form,headers:{"Accept":"application/json"}});
  let body;
  try{body=await response.json();}
  catch(e){
   throw Error(response.status===413?"حجم الصورة أكبر من الحد المسموح؛ جرّب صورة أصغر.":"خدمة التحليل غير متاحة حاليًا. حاول مرة أخرى.");
  }
  if(!response.ok){const d=body.detail;throw Error(typeof d==="string"?d:"تعذر إتمام تحليل البيانات.");}
  last=body;render(body);
  $("result").classList.remove("hidden");
  $("result").scrollIntoView({behavior:"smooth",block:"start"});
 }catch(e){feedback(e.message||"تعذّر الاتصال بالخدمة؛ أعد المحاولة.");}
 finally{$("submit").disabled=false;$("progress").classList.add("hidden");}
});
$("research-run").addEventListener("click",async()=>{
 const feedbackBox=$("research-feedback"),resultBox=$("research-result"),btn=$("research-run");
 feedbackBox.classList.add("hidden");resultBox.classList.add("hidden");
 const imageType=document.querySelector('input[name="image_type"]:checked').value;
 if(imageType!=="fundus"){feedbackBox.textContent="اختر نوع الصورة «قاع العين» أولًا. لا تُحلّل كاميرا الجوال العادية الشبكية.";feedbackBox.classList.remove("hidden");return;}
 if(!currentFile){feedbackBox.textContent="أرفق صورة اختبار لقاع العين في القسم الأول.";feedbackBox.classList.remove("hidden");return;}
 if(!$("research-synthetic").checked || !$("research-transfer").checked){
  feedbackBox.textContent="لا بد من تأكيد نوع الصورة التجريبية والموافقة الصريحة على إرسالها إلى المزود البحثي.";
  feedbackBox.classList.remove("hidden");return;
 }
 btn.disabled=true;btn.textContent="جارٍ الاتصال بالنموذج البحثي…";
 try{
  const optimized=await prepareForUpload(currentFile);
  if(!["image/png","image/jpeg"].includes(optimized.type)){throw Error("اختر صورة JPG أو PNG للنموذج البحثي.");}
  if(optimized.size>3*1024*1024){throw Error("يجب أن تكون صورة الاختبار أقل من 3 ميجابايت.");}
  const body=new FormData();
  body.append("image_type","fundus");
  body.append("synthetic_test_only","true");
  body.append("external_transfer_consent","true");
  body.append("file",optimized,optimized.name);
  const response=await fetch("/api/research/fundus",{method:"POST",body,headers:{"Accept":"application/json"}});
  let data;
  try{data=await response.json();}catch(e){throw Error("تعذّرت قراءة استجابة النموذج البحثي.");}
  if(!response.ok){throw Error(typeof data.detail==="string"?data.detail:"النموذج البحثي الخارجي غير متاح. لم يتم إنتاج نتيجة.");}
  const model=data.research_model;
  $("research-grade").textContent=model.research_grade_label+" (درجة بحثية "+model.research_grade+" من 4).";
  $("research-warning").textContent=model.warn;
  $("research-privacy").textContent=model.privacy;
  resultBox.classList.remove("hidden");
 }catch(error){
  feedbackBox.textContent=error.message||"تعذر الاتصال بالنموذج البحثي؛ لم يتم إنشاء تصنيف.";
  feedbackBox.classList.remove("hidden");
 }finally{btn.disabled=false;btn.textContent="تجربة نموذج الشبكية البحثي";}
});
let visualOverlayUrl=null;
$("visual-run").addEventListener("click",async()=>{
 const fb=$("visual-feedback"),output=$("visual-result"),btn=$("visual-run");
 fb.classList.add("hidden");output.classList.add("hidden");visualOverlayUrl=null;
 if(document.querySelector('input[name="image_type"]:checked').value!=="fundus"){
  fb.textContent="يجب اختيار صورة قاع العين، وليس صورة مقدمة العين.";fb.classList.remove("hidden");return;
 }
 if(!currentFile){fb.textContent="ارفع صورة قاع عين تجريبية أولًا.";fb.classList.remove("hidden");return;}
 if(!$("visual-ack").checked){fb.textContent="يلزم الإقرار بأن هذه خريطة تباين تجريبية غير تشخيصية.";fb.classList.remove("hidden");return;}
 btn.disabled=true;btn.textContent="جارٍ استكشاف التباين البصري…";
 try{
  const file=await prepareForUpload(currentFile);
  const form=new FormData();form.append("image_type","fundus");
  form.append("research_acknowledgement","true");form.append("file",file,file.name);
  const response=await fetch("/api/research/visual-candidates",{method:"POST",body:form,headers:{"Accept":"application/json"}});
  let body;
  try{body=await response.json();}catch(e){throw Error("تعذر قراءة بيانات خريطة التباين.");}
  if(!response.ok){throw Error(typeof body.detail==="string"?body.detail:"تعذر استكشاف المناطق المرشحة.");}
  const v=body.visual_analysis;
  $("visual-counts").textContent="المناطق الداكنة المرشحة: "+v.dark_visual_regions+" | الفاتحة المرشحة: "+v.bright_visual_regions+" | المعروضة: "+v.displayed_visual_regions+". هذه ليست آفات مؤكدة.";
  $("visual-warning").textContent=body.disclaimer;
  visualOverlayUrl=body.annotated_preview;
  $("visual-image").src=visualOverlayUrl;
  output.classList.remove("hidden");
 }catch(e){fb.textContent=e.message||"لم تكتمل التجربة.";fb.classList.remove("hidden");}
 finally{btn.disabled=false;btn.textContent="عرض المناطق المرشحة على صورة الشبكية";}
});
$("visual-download").addEventListener("click",()=>{
 if(!visualOverlayUrl)return;
 const a=document.createElement("a");a.href=visualOverlayUrl;a.download="fahes_visual_candidates_NOT_DIAGNOSTIC.png";
 document.body.appendChild(a);a.click();a.remove();
});
function render(data){
 const t=data.triage,q=data.quality;
 $("risk").className="risk "+t.priority;
 $("risk-title").textContent=t.title;$("risk-action").textContent=t.action;
 $("quality-stats").replaceChildren();
 if(q){
  $("quality-text").textContent=(q.ok?"استوفت العتبات التقنية التجريبية":"تحتاج إعادة التصوير")+
   "؛ هذه النتيجة لا تتنبأ بصحة العين أو مرضها.";
  const stats=[
   "متوسط السطوع التقريبي: "+q.brightness+" / 255",
   "مؤشر وضوح التفاصيل: "+q.sharpness,
   "الأبعاد: "+q.source_width+" × "+q.source_height+" بكسل",
   "نسبة الإضاءة العالية: "+Math.round(q.highlight_fraction*1000)/10+"%"
  ];
  if(q.warnings.length)stats.push(...q.warnings);
  const items=$("quality-stats");
  stats.forEach(text=>{const li=document.createElement("li");li.textContent=text;items.appendChild(li);});
 }else $("quality-text").textContent="لم تُرفع صورة. لا توجد نتيجة جودة، ولا يغيّر ذلك أولوية الأعراض.";
 const ul=$("reasons");ul.replaceChildren();
 t.reasons.forEach(reason=>{const li=document.createElement("li");li.textContent=reason;ul.appendChild(li);});
 $("eye-note").textContent=t.image_note;
}
function download(text,name,type){
 const blob=new Blob([text],{type});const a=document.createElement("a");
 const url=URL.createObjectURL(blob);a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("download-fhir").addEventListener("click",()=>{if(last)download(JSON.stringify(last.fhir,null,2),"fahes_fhir.json","application/fhir+json;charset=utf-8");});
$("download-md").addEventListener("click",()=>{
 if(!last)return;const t=last.triage,q=last.quality;
 const parts=["# تقرير فاحص التجريبي","","**غير تشخيصي:** التوجيه يعتمد على الأعراض فقط؛ لم يُنفّذ كشف أمراض من الصورة.",
 "## أولوية التوجيه وفق الاستبيان",t.title,"",t.action,"","## المعلومات المُبلّغ عنها",...t.reasons.map(r=>"- "+r),
 "","## جودة الصورة التقنية (غير تشخيصية)",q?(q.ok?"اجتازت عتبات الجودة التجريبية":"تحتاج إعادة تصوير"):"لا توجد صورة مرفوعة",
 ...(q?["- السطوع: "+q.brightness+"/255","- مؤشر الحدة: "+q.sharpness,
 "- الأبعاد: "+q.source_width+" × "+q.source_height,
 ...q.warnings.map(w=>"- ملاحظة: "+w)]:[]),
 "","## حدود الفحص","لا توجد نتيجة «سليم/غير سليم» للصورة؛ قد تتساوى أولوية التوجيه بين صور مختلفة إذا كانت إجابات الاستبيان نفسها.",t.image_note];
 download(parts.join("\n"),"fahes_report.md","text/markdown;charset=utf-8");
});
$("print").addEventListener("click",()=>{if(last)window.print();});
window.addEventListener("pagehide",()=>{stopCamera();if(previewURL)URL.revokeObjectURL(previewURL);});
})();
</script>
</body></html>
'''
