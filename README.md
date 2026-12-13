# روشتي v3 — قارئ روشتات (base نضيف)

> **الريبو ده هو الـ base الجديد النضيف.** التطبيق القديم والـ bridge لسه في ريبو
> تاني: [Roshtaty-Prescription-reader](https://github.com/kerolosmichelle/Roshtaty-Prescription-reader)،
> ومحدش فيهم اتغير ولا اتمسح. المشروع هنا مستقل بذاته ومش بيتشارك أي كود معاهم.

---

## ١. اللي بيشتغل النهارده

- `POST /api/v1/read`: صورة داخلة، `RX_BEGIN/RX_END` JSON خارج، ومقارنة بين ٣ قراءات، وتحقّق من القاعدة، وصندوق unclear.
- `POST /api/v1/corrections` + `GET /api/v1/examples/stats`: مكتبة تصحيحات بتخزن كل تصحيح مع الفرق (diff) وخصايص الصورة.
- `GET /api/v1/health`: حالة كل provider، والقاعدة، والمكتبة.
- صفحة واحدة: رفع، تجهيز الصورة في المتصفح (تصغير + مسح EXIF)، فحص وضوء، جدول، صندوق unclear، الرد الخام، وزرار «صحّح».
- ٤٧ اختبار بيعدّوا بالـ mock provider، منهم مسار الاختلاف ومسار الصورة غير المقروءة.
- قاعدة الأدوية الحقيقية جوه الريبو: ١٤٧٧٠ منتج (٣٠٦٧ من الطبقة المجتمعية + ١١٧٠٣ من لقطة هيئة الدواء).
- **بدون أي مفتاح**: `MOCK_MODE=auto` بيشغّل ٣ providers وهميين، فالمسار كله بيشتغل من غير شبكة ولا فلوس.

اللي **مش** شغال من غير مفتاح: قراءة صورة حقيقية بـ Gemini أو OpenRouter أو Cloudflare.

---

## ٢. التشغيل في ٥ دقايق

```bash
git clone https://github.com/kerolosmichelle/rx-reader.git roshtaty-v3
cd roshtaty-v3

python -m venv .venv
source .venv/bin/activate        # ويندوز: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # سيب القيم فاضية الأول
# القاعدة الحقيقية (14,770 منتج) جوه الريبو خلاص: مفيش خطوة زيادة
# scripts/build_db.py بيبني نسخة تطوير صغيرة لو احتجت واحدة

uvicorn app.main:app --reload --port 8000
```

افتح `http://localhost:8000` وارفع صورة. من غير أي مفتاح هتشوف قراءة
وهمية (synthetic) بتوريك المسار كله شغال: جدول + صندوق unclear + تحقق.

صورة اصطناعية جاهزة للتجربة: `samples/synthetic_rx_1.png`.

### أوامر مفيدة

```bash
pytest -q                                   # الاختبارات
curl -s localhost:8000/api/v1/health | python -m json.tool
curl -s -X POST localhost:8000/api/v1/read -F "image=@samples/synthetic_rx_1.png"
python eval/score.py                        # تقرير التقييم (محتاج صور وإجابات)
```

### تجربة الاختلاف بين القراءات

```bash
MOCK_VARIANT=agree      # التلاتة متفقين: جدول كامل
MOCK_VARIANT=split      # واحد مختلف: خانة بتروح unclear (الافتراضي)
MOCK_VARIANT=unreadable # مفيش حاجة مقروءة: جدول فاضي وصندوق unclear
```

---

## ٣. المفاتيح (اختياري، ومن غير أي اشتراك مدفوع)

كل provider ليه متغير بيئة لوحده. **مفيش مفتاح في الكود ولا في الريبو.**
لو مفتاح مش موجود، الـ adapter بيرجّع رسالة واضحة والسيرفر بيفضل شغال.

| Provider | المتغيرات | من فين |
| --- | --- | --- |
| Gemini | `GEMINI_API_KEY`, `GEMINI_MODEL` | Google AI Studio → Get API key |
| OpenRouter | `OPENROUTER_API_KEY`, `OPENROUTER_MODELS` | openrouter.ai → Keys (موديل واحد بس، مش كل المجاني) |
| Cloudflare | `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_VISION_MODEL` | Cloudflare dashboard → Workers AI |

بعد ما تحط مفتاح واحد على الأقل: `MOCK_MODE=off` عشان تمنع الوهمي، وشوف
`/api/v1/health` بيتأكد إن الـ provider اشتغل.

**قبل أي صورة حقيقية**: اقرا شروط الاستخدام وسياسة البيانات للموديل نفسه.
Gemini Free مكتوب في صفحة تسعيره إن المحتوى بيستخدم لتحسين المنتجات، وده
معناه إن الروشتة مش مكانها (القسم ١٠ من المواصفات).

---

## ٤. المتغيرات كلها

شوف `.env.example` (كل المتغيرات، من غير أي قيمة حقيقية). أهمها:

| المتغير | الافتراضي | معناه |
| --- | --- | --- |
| `PROMPT_VERSION` | `reader_v1` | اسم ملف الـ prompt في `app/prompts/` |
| `CONSENSUS_MIN` | `2` | أقل عدد قراءات لازم تتفق على الاسم |
| `MAX_EXAMPLES` | `3` | أقصى عدد أمثلة في الـ prompt |
| `REQUEST_TIMEOUT_S` | `60` | مهلة كل provider |
| `TOTAL_TIMEOUT_S` | `90` | مهلة الطلب كله |
| `IMAGE_MAX_MB` | `10` | أقصى حجم قبل التصغير |
| `IMAGE_MAX_SIDE` | `1600` | أطول ضلع بعد التصغير |
| `STORE_RAW` | `false` | تخزين الرد الخام (للصور الاصطناعية بس) |
| `DELETE_IMAGE_AFTER` | `true` | مسح الصورة بعد الطلب |
| `MOCK_MODE` | `auto` | `auto` / `on` / `off` |
| `MOCK_VARIANT` | `split` | `agree` / `split` / `unreadable` |

---

## ٥. الهيكل

```
roshtaty-v2/
  app/
    main.py                  # FastAPI + تحميل الإعدادات والقاعدة
    routes/
      read.py                # POST /api/v1/read
      corrections.py         # POST /api/v1/corrections + /examples/stats
      health.py              # GET /api/v1/health
    providers/
      base.py                # الواجهة الواحدة + retries + circuit breaker
      gemini.py openrouter.py cloudflare.py
      mock.py                # ٣ قراءات وهمية للتطوير والاختبار
    core/
      image.py               # تجهيز + فحص وضوء
      normalize.py           # تطبيع لاتيني وعربي
      consensus.py           # المقارنة: اتفاق أو unclear
      validate.py            # قاعدة الأدوية + المطابقة
      examples.py            # مكتبة التصحيحات + بلوك الأمثلة
      cache.py               # كاش ٣٠ يوم على الديسك
    contract.py              # عقد الـ JSON + البارس
    config.py                # كل الإعدادات من .env
    prompts/reader_v1.txt    # الـ prompt كامل، في ملف لوحده
    data/medicines.db        # قاعدة الأدوية الحقيقية: 14,770 منتج (شوف §٨)
    data/examples/           # مكتبة التصحيحات
  web/                       # الصفحة الواحدة (بدون build)
  eval/                      # score.py + labels + report.md
  scripts/build_db.py        # يبني القاعدة من data/seed
  data/seed/                 # بذرة القاعدة (CSV)
  tests/                     # ٤٧ اختبار
```

---

## ٦. الـ API

### `POST /api/v1/read`

multipart: `image` (ملف واحد) + اختياري `allow_low_quality=true`، `save_example=true`، `consent`، `doctor_style`.

- `200`: النتيجة الكاملة (`medicines`, `unclear`, `confidence`, `providers`, `validation`, `quality`, `raw_replies`).
- `422`: صورة مرفوضة (صيغة، حجم، أو فحص وضوء). فحص الوضوء بيرجع `can_continue: true` يعني المستخدم يقدر يكمّل بالصورة دي.
- `502`: كل الـ providers فشلت، ومعاها سبب مفهوم.
- `503`: مفيش provider متظبط.
- `504`: الطلب عدّى المهلة الكلية.

### `POST /api/v1/corrections`

```json
{
  "image_id": "…",
  "corrected_result": {"medicines": [{"name": "…", "strength": "…", "form": "…", "dose": "…", "frequency": "…", "duration": "…"}], "unclear": [], "notes": ""},
  "consent": "synthetic"
}
```

`consent` واحدة من `synthetic` / `written_by_colleague` / `none`. الصورة
بتتحفظ بس في أول حالتين، وفي `none` الـ JSON بس هو اللي بيفضل.

---

## ٧. الخصوصية (قواعد تشغيل، مش توصيات)

- ممنوع رفع روشتة مريض حقيقي على أي tier مجاني بيسمح للمزود باستخدام البيانات.
- الصورة بتتمسح بعد الطلب في الوضع الافتراضي (`DELETE_IMAGE_AFTER=true`)، واللي بيفضل هو الـ JSON وبصمة SHA-256.
- EXIF بيتمسح في المتصفح (مكان التصوير واسم الجهاز) قبل أي رفع.
- ممنوع تخزين اسم المريض أو رقمه أو عنوانه أو الرقم القومي، ولا صورة روشتة حقيقية، ولا مفاتيح API.
- `.gitignore` بيمنع `.env`، ومجلد الجلسات، وصور الأمثلة، وصور التقييم.

---

## ٨. الفرق بين المواصفات والواقع (لازم يتعرف)

1. **قاعدة الأدوية**: اللي في الريبو هي الملف الحقيقي بتاع المشروع
   (`app/data/medicines.db`)، والعدد المتحقق منه: **14,770 منتج** في
   `v_rx_products` = 3,067 صف في `rx_medicines` (فيهم التركيب) + 11,703 صف في
   `rx_eda_products`، وكمان 616 مطابقة شكل خام (`rx_eda_form_map`)، 106 مكوّن
   (`rx_ingredients`)، 2,189 مطابقة بين الطبقتين (`rx_product_matches`)،
   و23 ملاحظة في `rx_data_gaps`. الملف اللي اتسلّم في 13 ديسمبر كان 27,617 صف
   وفيه 8,224 مكملات وتجميل؛ الرقمين مش نفس الحاجة، واللي في الريبو هو اللي
   الكود بيشتغل عليه (القسم ١٣). مجلد `data/seed/` لسه موجود، بس `scripts/build_db.py`
   بيبني نسخة تطوير صغيرة (٧٤ صف) وبيستبدل الملف الحقيقي لو شغّلته.
2. **endpoints الـ providers**: مسارات Gemini وOpenRouter وCloudflare
   مكتوبة من التوثيق ومش متجربة بمفتاح حقيقي. أول ما يبقى فيه مفتاح، جرّب
   صورة واحدة وشوف الرد في `/api/v1/health`.
3. **حدود فحص الوضوء** (90 / 60-210 / 4% / 40) نقطة بداية من المواصفات،
   متظبطة على صور مصنفة يدوياً لسه.
4. **`layout`** في خصائص التصحيح بيتسجل `unknown` لحد ما يبقى فيه مصنف
   للورقة (مطبوع / مكتوب بإيد).
5. **ميزانية الـ providers**: الـ circuit breaker والـ retries شغالين، لكن
   عدّاد الطلبات اليومية لكل provider لسه مش متطبق (القسم ٩).
6. **الأمثلة بصور**: الـ prompt بيبعت صور الأمثلة للـ providers اللي بتقبل
   أكتر من صورة (Gemini وOpenRouter)، وCloudflare بياخد النص بس.
7. **الـ prompt** منسوخ حرفياً من المواصفات في `app/prompts/reader_v1.txt`؛
   أي تعديل عليه يبقى إصدار جديد (`reader_v2.txt` + `PROMPT_VERSION`) مش
   تعديل على الملف ده.

---

## ٩. التقييم

`eval/score.py` بيقرا ملفات إجابة من `eval/labels/` ونتايج من
`eval/results/`، وبيطلع `eval/report.md`: كل خانة لوحدها، والمطبوع والخط في
جداول منفصلة، وكل رقم معاه عدد الحالات. شوف `eval/labels/README.md`.

قاعدة صارمة: ممنوع تظبط الـ prompt وتقيس على نفس الصور. مجموعة `dev`
ومجموعة `test` منفصلتين من أول يوم.

---

## ١٠. أول ٣ حاجات تبنيها بعد كده

1. **مفتاح حقيقي واحد + صورة واحدة**: جرّب Gemini (أو OpenRouter) على صورة
   اصطناعية، وشوف الـ 3 قراءات فعلًا بتختلف إزاي، وسجّل عدد الطلبات اليومي
   المسموح من حسابك في `/api/v1/health`.
2. **قاعدة الأدوية الحقيقية**: استبدل `app/data/medicines.db` بالملف الكامل
   بنفس الجداول والـ view `v_rx_products`، وعدّ الصفوف، واكتب الرقم.
3. **مجموعة تقييم مقفولة (60 صورة)**: 20 مطبوعة، 20 خط واضح، 20 خط صعب، مع
   إجابات مرجعية، وتشغيل `eval/score.py` مرة واحدة قبل أي تحسين للـ prompt.

---

## ١١. الشغل مع حد تاني

- فرع لكل واحد: `git checkout -b feature/<اسم>`، و`main` بيفضل شغال.
- متعدّلش `app/prompts/reader_v1.txt` — إصدار جديد بدل التعديل.
- أي تغيير في `consensus.py` أو `validate.py` لازم معاه اختبار في `tests/`.
- متضيفش صور روشتات حقيقية في الريبو، ولا في `eval/images/`.
