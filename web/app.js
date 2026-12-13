/* روشتي - صفحة واحدة. تجهيز الصورة وفحص الوضوء في المتصفح قبل أي استدعاء API. */

const MAX_MB = 10;
const MAX_SIDE = 1600;
const JPEG_QUALITY = 0.85;
const SLOW_HINT_AFTER_S = 20;

// حدود بوابة الوضوء بتيجي من السيرفر عند التحميل: `data/quality_gate.json` هو
// المصدر الوحيد، و`/api/v1/health` بيوزّعها. مفيش أي رقم مكتوب هنا، عشان
// مستحيل الواجهة ترفض صورة السيرفر بيقبلها.
//
// قبل ما الحدود توصل (السيرفر لسه بيقوم)، البوابة في المتصفح مش بتمنع حاجة:
// بتبعت الصورة والسيرفر هو اللي يقرر. الرفض الحقيقي بييجي من `/api/v1/read`
// بكود `low_quality`، والواجهة بتعرض أسبابه وزرار «كمّل على مسؤوليتي».
let QUALITY = null;

function applyQualityGate(health) {
  const gate = health && health.quality_gate;
  if (!gate || !gate.blocking || !gate.advisory) return;
  const blocking = gate.blocking;
  const advisory = gate.advisory;
  QUALITY = {
    blocking: {
      inkContrastMin: blocking.ink_contrast_min,
      inkRatioMin: blocking.ink_ratio_min,
      paperLumaMin: blocking.paper_luma_min,
      paperLumaMax: blocking.paper_luma_max,
      clippedBrightMax: blocking.clipped_bright_max,
      blurMin: blocking.blur_min,
    },
    advisory: {
      blurSoftMax: advisory.blur_soft_max,
      inkContrastSoftMin: advisory.ink_contrast_soft_min,
      glareMax: advisory.glare_max,
    },
  };
}

/* أسماء المزوّدين ما تظهرش للمستخدم. الاسم الداخلي بيفضل زي ما هو في الـ API
   وفي الـ DOM (data-provider)، وده بس اللي بيتعرض: «محرك ١»، «محرك ٢»…
   الترتيب ثابت في الصفحة عشان الأرقام تفضل مربوطة بنفس المحرك. */
const ENGINE_LABELS = new Map();

function engineName(rawName) {
  const key = String(rawName || "").trim();
  if (!key) return "محرك";
  if (!ENGINE_LABELS.has(key)) {
    ENGINE_LABELS.set(key, `محرك ${ENGINE_LABELS.size + 1}`);
  }
  return ENGINE_LABELS.get(key);
}

/* أي اسم بائع أو موديل ممكن ييجي من السيرفر أو من نص خطأ: بيتشال من العرض. */
const VENDOR_WORDS = /(gemini|groq|openrouter|cloudflare|anthropic|claude|openai|gpt[\w.-]*|qwen[\w./-]*|moondream[\w.-]*|nemotron[\w./-]*|llama[\w.-]*|mistral[\w.-]*|mock-[a-z]+)/gi;

function scrubVendors(text) {
  if (text === undefined || text === null) return "";
  return String(text).replace(VENDOR_WORDS, "محرك");
}

const FIELDS = ["name", "strength", "form", "dose", "frequency", "duration"];
const FIELD_LABELS = {
  name: "الدوا",
  strength: "التركيز",
  form: "الشكل",
  dose: "الجرعة",
  frequency: "عدد المرات",
  duration: "المدة",
};

const ERROR_KIND_LABELS = {
  quota: "حد الاستخدام خلص",
  network: "مشكلة في الشبكة",
  service: "خطأ في الخدمة",
  key: "المفتاح مش مظبوط",
  request: "الطلب نفسه مرفوض",
  parse: "الرد جه بشكل مش مفهوم",
  unknown: "خطأ غير معروف",
};

// احتياطي بس: الرسايل نفسها بتيجي من البوابة (نفس كلام السيرفر). المفاتيح
// دي بتستخدم لو كود جديد ظهر قبل ما الواجهة تتحدث.
const QUALITY_LABELS = {
  no_ink: "مفيش كتابة واضحة في الصورة",
  too_dark: "الإضاءة ضعيفة",
  too_bright: "الإضاءة قوية أوي والورق محروق",
  low_contrast: "تباين ضعيف بين الحبر والورق",
  blurry: "الصورة مش واضحة",
  soft_focus: "الصورة طرية شوية",
  faint_ink: "الكتابة باهتة شوية",
  glare: "فيه انعكاس على الورق",
};

const state = {
  file: null,
  prepared: null,
  quality: null,
  result: null,
  health: null,
  controller: null,
  timer: null,
  startedAt: 0,
  lastAllowLowQuality: false,
};

const $ = (id) => document.getElementById(id);

function show(id, visible = true) {
  $(id).hidden = !visible;
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[character]));
}

/* الأرقام والأسماء اللاتينية جوه نص عربي بتتقلب، فبنثبت اتجاهها. */
function ltr(text) {
  return `<span class="ltr" dir="ltr">${escapeHtml(text)}</span>`;
}

/* ---------- حالة النظام (mock / live / القاعدة) ---------- */

async function loadHealth() {
  try {
    const response = await fetch("/api/v1/health", { headers: { Accept: "application/json" } });
    if (!response.ok) return;
    state.health = await response.json();
    applyQualityGate(state.health);
    renderBanner(state.health);
  } catch (error) {
    /* الصفحة بتشتغل عادي من غير البانر */
  }
}

function renderBanner(health) {
  const banner = $("status-banner");
  const providers = (health.providers || []).filter((provider) => provider.available);
  const parts = [];
  if (health.mode === "mock") {
    parts.push("وضع تجريبي: القراءة جاية من providers وهميين، مش من الصورة. المسار كله شغال من غير مفاتيح ولا فلوس.");
  }
  if (!providers.length) {
    parts.push("مفيش provider متاح: ضيف مفتاح في .env أو سيب MOCK_MODE=auto.");
  } else if (health.mode !== "mock") {
    parts.push(`القراءات شغالة على ${providers.length} محركات.`);
  }
  if (health.database && health.database.available === false) {
    parts.push("قاعدة الأدوية مش محمّلة، فالتحقق من الأسماء متوقف.");
  }
  if (!parts.length) {
    banner.hidden = true;
    return;
  }
  banner.textContent = parts.join(" ");
  banner.classList.toggle("banner-warn", health.mode === "mock" || !providers.length);
  banner.hidden = false;
}

/* ---------- تجهيز الصورة ---------- */

async function loadBitmap(file) {
  if ("createImageBitmap" in window) {
    try {
      return await createImageBitmap(file, { imageOrientation: "from-image" });
    } catch (error) {
      /* بعض المتصفحات مش بتقبل الخيار: بنكمل بالمسار التاني */
    }
  }
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = reject;
      image.src = url;
    });
    return image;
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function prepare(file) {
  const bitmap = await loadBitmap(file);
  const width = bitmap.width || bitmap.naturalWidth;
  const height = bitmap.height || bitmap.naturalHeight;
  const scale = Math.min(1, MAX_SIDE / Math.max(width, height));

  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  const context = canvas.getContext("2d");
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);

  // إعادة الترميز بتمسح كل EXIF (مكان التصوير واسم الجهاز)
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", JPEG_QUALITY));
  return { blob, canvas };
}

/* فحص الوضوء بيتم على نفس البايتات اللي هتتبعت للسيرفر (JPEG بعد التصغير)،
   مش على بكسلات الـ canvas الأصلية: ضغط JPEG بيغيّر تفاصيل الحواف، والحدّة
   بتتقاس على الحواف. ده بيقرّب أرقام المتصفح من أرقام الباك اند. */
async function decodeForQuality(blob, side = 800) {
  const bitmap = await loadBitmap(blob);
  const width = bitmap.width || bitmap.naturalWidth;
  const height = bitmap.height || bitmap.naturalHeight;
  const scale = Math.min(1, side / Math.max(width, height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  const context = canvas.getContext("2d");
  // التصغير بجودة عالية: الباك اند بيصغّر بـ LANCZOS، والفرق في إعادة
  // التشكيل بيفرق في قياس الحدّة (لابلاسيان).
  context.imageSmoothingEnabled = true;
  context.imageSmoothingQuality = "high";
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return canvas;
}

function grayscale(canvas, side = 800) {
  const scale = Math.min(1, side / Math.max(canvas.width, canvas.height));
  const small = document.createElement("canvas");
  small.width = Math.max(1, Math.round(canvas.width * scale));
  small.height = Math.max(1, Math.round(canvas.height * scale));
  const context = small.getContext("2d");
  context.drawImage(canvas, 0, 0, small.width, small.height);
  const { data } = context.getImageData(0, 0, small.width, small.height);
  const gray = new Float32Array(small.width * small.height);
  for (let i = 0, p = 0; i < data.length; i += 4, p += 1) {
    gray[p] = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
  }
  return { gray, width: small.width, height: small.height };
}

function laplacianVariance({ gray, width, height }) {
  let sum = 0;
  let sumSquares = 0;
  let count = 0;
  for (let y = 1; y < height - 1; y += 1) {
    for (let x = 1; x < width - 1; x += 1) {
      const i = y * width + x;
      const value = 4 * gray[i] - gray[i - 1] - gray[i + 1] - gray[i - width] - gray[i + width];
      sum += value;
      sumSquares += value * value;
      count += 1;
    }
  }
  if (!count) return 0;
  const mean = sum / count;
  return sumSquares / count - mean * mean;
}

function histogramOf(gray) {
  const histogram = new Uint32Array(256);
  for (let i = 0; i < gray.length; i += 1) {
    histogram[Math.max(0, Math.min(255, Math.round(gray[i])))] += 1;
  }
  return histogram;
}

/* نفس `_percentile` في الباك اند: أول قيمة التراكم بتوصل النسبة المطلوبة. */
function percentileFromHistogram(histogram, total, fraction) {
  if (!total) return 0;
  const target = total * fraction;
  let running = 0;
  for (let value = 0; value < 256; value += 1) {
    running += histogram[value];
    if (running >= target) return value;
  }
  return 255;
}

const round2 = (value) => Math.round(value * 100) / 100;
const round4 = (value) => Math.round(value * 10000) / 10000;
const round5 = (value) => Math.round(value * 100000) / 100000;

/* نفس `measure()` في app/providers/ocr/quality_gate.py:
   الورق = الوسيط العلوي (p80)، الحبر = p1، والتباين = الفرق بينهم.
   نسبة الحبر بتتحسب على البكسلات الأغمق من (الورق - 40).

   الصيغ والحدود متماثلة، لكن المتصفح مش بيعمل LANCZOS زي Pillow، فقياس
   الحدّة (لابلاسيان) بيفرق: على ٤ صور قياس الفرق كان 1.5% في صورة، و35%
   في التانية. paper_luma بيطلع مطابق، وink_ratio وink_contrast بيفرقوا
   ~2% و~6%. عشان كده الفحص هنا تحذيري: السيرفر هو اللي بيقول الكلمة الأخيرة،
   وكارت «الصورة مش واضحة» فيه زرار «كمّل على مسؤوليتي» دايمًا. */
function measureQuality(canvas) {
  const small = grayscale(canvas);
  const histogram = histogramOf(small.gray);
  const total = small.gray.length || 1;
  const blur = laplacianVariance(small);

  const paper = percentileFromHistogram(histogram, total, 0.8);
  const ink = percentileFromHistogram(histogram, total, 0.01);
  const inkCut = Math.max(0, Math.trunc(paper - 40));
  let inkPixels = 0;
  for (let value = 0; value < inkCut; value += 1) inkPixels += histogram[value];
  let clippedBright = 0;
  for (let value = 250; value < 256; value += 1) clippedBright += histogram[value];
  let sum = 0;
  for (let i = 0; i < small.gray.length; i += 1) sum += small.gray[i];

  return {
    blur_variance: round2(blur),
    paper_luma: round2(paper),
    ink_luma: round2(ink),
    ink_contrast: round2(paper - ink),
    ink_ratio: round5(inkPixels / total),
    clipped_bright_ratio: round4(clippedBright / total),
    glare_ratio: round4(clippedBright / total),
    brightness: round2(sum / total),
    contrast: round2(
      percentileFromHistogram(histogram, total, 0.95) - percentileFromHistogram(histogram, total, 0.05),
    ),
  };
}

/* نفس `evaluate()`: المانع بيرفض، والتحذير بيكمّل. الترتيب والكلام زي الباك اند. */
function evaluateQuality(metrics) {
  // مفيش حدود لسه: منمنعش حاجة، والسيرفر بيقرر
  if (!QUALITY) {
    return { passed: true, metrics, warnings: [], blocking: [], advisory: [] };
  }
  const blocking = QUALITY.blocking;
  const advisory = QUALITY.advisory;
  const warnings = [];
  const add = (code, message, value, isBlocking) => {
    warnings.push({ code, message, value, blocking: isBlocking });
  };

  if (metrics.ink_ratio < blocking.inkRatioMin) {
    add("no_ink", "مفيش كتابة واضحة في الصورة. قرّب الورقة من الكاميرا وصوّرها تاني.", metrics.ink_ratio, true);
  }
  if (metrics.paper_luma < blocking.paperLumaMin) {
    add("too_dark", "الإضاءة ضعيفة. صوّر في نور أحسن.", metrics.paper_luma, true);
  } else if (metrics.paper_luma > blocking.paperLumaMax || metrics.clipped_bright_ratio > blocking.clippedBrightMax) {
    add("too_bright", "الإضاءة قوية أوي والورق محروق. بعّد الإضاءة عن الورق.", metrics.paper_luma, true);
  }
  if (metrics.ink_contrast < blocking.inkContrastMin) {
    add("low_contrast", "تباين ضعيف بين الحبر والورق. صوّر في نور أحسن أو من غير فلاش.", metrics.ink_contrast, true);
  }
  if (metrics.blur_variance < blocking.blurMin) {
    add("blurry", "الصورة مش واضحة، صوّر تاني في نور أحسن وثبّت الإيد.", metrics.blur_variance, true);
  }

  // تحذيرات مش مانعة: بتتنبأ للمستخدم من غير ما تقفل الطريق
  if (blocking.blurMin <= metrics.blur_variance && metrics.blur_variance < advisory.blurSoftMax) {
    add("soft_focus", "الصورة طرية شوية. لو القراءة طلعت ناقصة جرّب صورة تانية.", metrics.blur_variance, false);
  }
  if (blocking.inkContrastMin <= metrics.ink_contrast && metrics.ink_contrast < advisory.inkContrastSoftMin) {
    add("faint_ink", "الكتابة باهتة شوية، راجع النتيجة قبل ما تعتمدها.", metrics.ink_contrast, false);
  }
  if (metrics.glare_ratio > advisory.glareMax) {
    add("glare", "فيه انعكاس على الورق، راجع النتيجة قبل ما تعتمدها.", metrics.glare_ratio, false);
  }

  return {
    passed: !warnings.some((warning) => warning.blocking),
    metrics,
    warnings,
    blocking: warnings.filter((warning) => warning.blocking),
    advisory: warnings.filter((warning) => !warning.blocking),
  };
}

function qualityCheck(canvas) {
  return evaluateQuality(measureQuality(canvas));
}

function qualityReasonList(items) {
  return items
    .map((item) => `<li>${escapeHtml(item.message || QUALITY_LABELS[item.code] || item.code)}</li>`)
    .join("");
}

function describeQualityMetrics(metrics) {
  if (!metrics) return "";
  const parts = [];
  if (metrics.ink_contrast !== undefined) parts.push(`تباين الحبر ${ltr(metrics.ink_contrast)}`);
  if (metrics.ink_ratio !== undefined) parts.push(`نسبة الحبر ${ltr(metrics.ink_ratio)}`);
  if (metrics.paper_luma !== undefined) parts.push(`لون الورق ${ltr(metrics.paper_luma)}`);
  if (metrics.blur_variance !== undefined) parts.push(`الحدّة ${ltr(metrics.blur_variance)}`);
  if (metrics.clipped_bright_ratio !== undefined) parts.push(`أجزاء محروقة ${ltr(metrics.clipped_bright_ratio)}`);
  if (metrics.glare_ratio !== undefined) parts.push(`الانعكاس ${ltr(metrics.glare_ratio)}`);
  return parts.join(" · ");
}

/* ---------- الرفع والقراءة ---------- */

function setError(message) {
  const node = $("upload-error");
  node.textContent = message;
  node.hidden = !message;
}

/* شريط الخطوات: ١ ارفع، ٢ اقرا، ٣ راجع */
function setStep(step) {
  const items = document.querySelectorAll("#steps li");
  items.forEach((item) => {
    const value = Number(item.dataset.step);
    item.classList.toggle("is-active", value === step);
    item.classList.toggle("is-done", value < step);
  });
}

function resetSteps() {
  ["step-quality", "step-error", "step-result", "step-correct", "step-loading"].forEach((id) => show(id, false));
}

async function onFile(file) {
  setError("");
  if (!file) return;

  const type = file.type || "";
  const looksLikeImage = /^image\/(jpeg|png|webp)$/.test(type) || /\.(jpe?g|png|webp)$/i.test(file.name || "");
  if (!looksLikeImage) {
    setError("الملف مش صورة مدعومة. JPEG أو PNG أو WebP بس.");
    return;
  }
  if (file.size > MAX_MB * 1024 * 1024) {
    setError(`الملف أكبر من ${MAX_MB} ميجا. صغّره أو صوّره بجودة أقل.`);
    return;
  }

  resetSteps();
  try {
    const { blob, canvas } = await prepare(file);
    state.file = file;
    state.prepared = { blob, canvas };
    state.result = null;

    $("preview").src = URL.createObjectURL(blob);
    show("preview-wrap", true);
    setStep(1);

    const qualityCanvas = await decodeForQuality(blob);
    const quality = qualityCheck(qualityCanvas);
    state.quality = quality;

    // الفحص هنا **مش بيمنع** حاجة. السبب: قياس المتصفح مش مطابق 100% لقياس
    // السيرفر (لابلاسيان على canvas مش LANCZOS زي Pillow)، فأي منع محلي ممكن
    // يرفض صورة السيرفر كان هيقبلها. القرار النهائي للسيرفر دايمًا، ولو رفض
    // الصورة بيفتح نفس الكارت بأسبابه وأرقامه وفيه «كمّل على مسؤوليتي».
    const local = quality.blocking.concat(quality.advisory);
    const note = $("quality-note");
    if (local.length) {
      note.innerHTML = `تحذير (مش مانع): ${local.map((item) => escapeHtml(item.message)).join(" ")} السيرفر هو اللي بيقول الكلمة الأخيرة.`;
      note.hidden = false;
    } else {
      note.hidden = true;
    }
    show("step-quality", false);
  } catch (error) {
    setError("مش قادرين نقرا الصورة دي. جرّب صورة تانية بصيغة JPEG أو PNG.");
    state.prepared = null;
    show("preview-wrap", false);
  }
}

function providerNames() {
  const providers = (state.health && state.health.providers) || [];
  const available = providers.filter((provider) => provider.available).map((provider) => provider.name);
  return available.length ? available : ["قراءة ١", "قراءة ٢", "قراءة ٣"];
}

function providerRows() {
  const names = providerNames();
  const list = $("progress");
  list.innerHTML = "";
  $("loading-count").textContent = String(names.length);
  names.forEach((name) => {
    const item = document.createElement("li");
    item.dataset.provider = name;
    item.innerHTML = `<span class="name">${ltr(engineName(name))}</span><span class="dot">بنسأل…</span>`;
    list.appendChild(item);
  });
}

function startTimer() {
  state.startedAt = Date.now();
  const tick = () => {
    const seconds = Math.floor((Date.now() - state.startedAt) / 1000);
    const slow = seconds >= SLOW_HINT_AFTER_S ? " · القراءة ممكن تاخد لحد ٩٠ ثانية، استنى شوية." : "";
    $("loading-elapsed").innerHTML = `استنينا ${ltr(seconds)} ثانية${slow}`;
  };
  tick();
  state.timer = setInterval(tick, 500);
}

function stopTimer() {
  if (state.timer) {
    clearInterval(state.timer);
    state.timer = null;
  }
}

function markProviderRow(name, ok) {
  const row = document.querySelector(`#progress li[data-provider="${CSS.escape(name)}"]`);
  if (!row) return;
  const dot = row.querySelector(".dot");
  dot.textContent = ok ? "ردّ" : "فشل";
  dot.classList.add(ok ? "done" : "fail");
}

async function runRead(allowLowQuality = false) {
  if (!state.prepared) return;
  state.lastAllowLowQuality = allowLowQuality;

  resetSteps();
  setStep(2);
  show("step-loading", true);
  providerRows();
  startTimer();
  setBusy(true);

  const controller = new AbortController();
  state.controller = controller;

  const form = new FormData();
  form.append("image", state.prepared.blob, "prescription.jpg");
  form.append("allow_low_quality", allowLowQuality ? "true" : "false");
  form.append("consent", "none");

  try {
    const response = await fetch("/api/v1/read", { method: "POST", body: form, signal: controller.signal });
    const body = await readJson(response);

    if (!response.ok) {
      show("step-loading", false);
      const detail = body && body.detail;
      if (response.status === 422 && detail && detail.code === "low_quality") {
        showServerQuality(detail);
        return;
      }
      showError(describeFailure(response.status, body));
      return;
    }

    state.result = body;
    (body.providers || []).forEach((provider) => markProviderRow(provider.name, provider.ok));
    render(body);
    show("step-loading", false);
    show("step-result", true);
    setStep(3);
  } catch (error) {
    show("step-loading", false);
    if (error && error.name === "AbortError") {
      setError("اتلغت القراءة. الصورة لسه موجودة، تقدر تجرّب تاني.");
      return;
    }
    showError({
      title: "مش قادرين نوصل للسيرفر",
      message: "اتأكد إن السيرفر شغال (uvicorn app.main:app) وإن النت شغال، وجرّب تاني.",
      detail: String(error && error.message ? error.message : error),
    });
  } finally {
    stopTimer();
    state.controller = null;
    setBusy(false);
  }
}

async function readJson(response) {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch (error) {
    return { detail: { message: text.slice(0, 500) } };
  }
}

function setBusy(busy) {
  ["read-btn", "quality-continue", "retry-btn", "reset-btn", "quality-retry"].forEach((id) => {
    const node = $(id);
    if (node) node.disabled = busy;
  });
  const loading = $("step-loading");
  loading.setAttribute("aria-busy", busy ? "true" : "false");
}

/* ---------- الأخطاء: كل كود ورسالته ---------- */

/* رفض السيرفر للصورة: نفس كارت «الصورة مش واضحة» باسباب السيرفر وأرقامه،
   وفيه «كمّل على مسؤوليتي» عشان المستخدم ما يعلقش في طريق مسدود. */
function showServerQuality(detail) {
  const warnings = (detail.warnings || []).map((warning) => ({ ...warning, blocking: true }));
  $("quality-reasons").innerHTML = qualityReasonList(warnings);
  $("quality-metrics").innerHTML = describeQualityMetrics(detail.metrics);
  show("step-quality", true);
}

function describeFailure(status, body) {
  const detail = body && body.detail !== undefined ? body.detail : body;
  const rawMessage = typeof detail === "string" ? detail : (detail && detail.message) || "";
  const message = scrubVendors(rawMessage);

  if (status === 422) {
    if (detail && detail.code === "low_quality") {
      return {
        title: "الصورة مش واضحة",
        message: "السيرفر رفض الصورة قبل ما يقراها. صوّر تاني في نور أحسن، أو كمّل على مسؤوليتك.",
        items: (detail.warnings || []).map((warning) => warning.message || QUALITY_LABELS[warning.code] || warning.code),
        detail: describeQualityMetrics(detail.metrics),
      };
    }
    return {
      title: "الصورة مرفوضة",
      message: message || "الصيغة أو الحجم أو أبعاد الصورة مش مقبولين.",
      detail: detail && detail.details ? scrubVendors(JSON.stringify(detail.details, null, 2)) : "",
    };
  }

  if (status === 413) {
    return { title: "الصورة كبيرة", message: "الصورة أكبر من الحد المسموح. صغّرها أو صوّر بجودة أقل." };
  }

  if (status === 502) {
    const providers = (detail && detail.providers) || [];
    return {
      title: "مفيش قراءة وصلت",
      message: message || "كل الـ providers فشلت في القراءة دي.",
      items: providers.map((provider) => {
        const kind = ERROR_KIND_LABELS[provider.error_kind] || ERROR_KIND_LABELS.unknown;
        return `${engineName(provider.name)}: ${kind}${provider.error ? ` (${scrubVendors(provider.error)})` : ""}`;
      }),
      detail: providers.length ? scrubVendors(JSON.stringify(providers, null, 2)) : "",
    };
  }

  if (status === 503) {
    return {
      title: "مفيش provider متظبط",
      message: message || "ضيف مفتاح واحد على الأقل في .env، أو خلي MOCK_MODE=auto عشان تجرب من غير مفاتيح.",
    };
  }

  if (status === 504) {
    return {
      title: "القراءة خدت وقت أطول من المسموح",
      message: message || "جرّب تاني، ولو بتتكرر شوف TOTAL_TIMEOUT_S في .env.",
    };
  }

  if (status >= 500) {
    return {
      title: "خطأ في السيرفر",
      message: message || "السيرفر رجّع خطأ. اللوج عنده التفاصيل.",
      detail: detail ? JSON.stringify(detail, null, 2) : "",
    };
  }

  return {
    title: "الطلب ما نجحش",
    message: message || `السيرفر رجّع ${status}.`,
    detail: detail ? JSON.stringify(detail, null, 2) : "",
  };
}

function showError(failure) {
  $("error-title").textContent = failure.title || "القراءة ما تمّتش";
  $("error-message").textContent = failure.message || "حصل خطأ غير متوقع.";

  const items = $("error-items");
  items.innerHTML = "";
  if (failure.items && failure.items.length) {
    failure.items.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      li.dir = "auto";
      items.appendChild(li);
    });
    items.hidden = false;
  } else {
    items.hidden = true;
  }

  const box = $("error-detail");
  if (failure.detail) {
    box.querySelector("pre").textContent = failure.detail;
    box.hidden = false;
  } else {
    box.hidden = true;
  }

  show("step-error", true);
  $("error-title").focus();
}

/* ---------- العرض ---------- */

const FORM_LABELS = {
  Tab: "أقراص",
  Cap: "كبسول",
  Syr: "شراب",
  Susp: "معلق",
  Oint: "مرهم",
  Creme: "كريم",
  Drops: "قطرة",
  Inj: "حقن",
  Supp: "لبوس",
  Inh: "استنشاق",
};

function formText(code) {
  const value = String(code || "").trim();
  if (!value) return "";
  const label = FORM_LABELS[value];
  return label ? `${value} (${label})` : value;
}

/* «review» يعني الاسم طابق القاعدة، بس التركيز أو الشكل أو تفصيل في الاسم
   مختلف. السطر بيتعرض للمراجعة: المكتوب والمنتج اللي في القاعدة جنب بعض،
   والسبب من السيرفر، مش حكم ولا خطأ. */
function reviewBox(validation) {
  const written = [];
  const strength = validation.strength || {};
  if (strength.value !== null && strength.value !== undefined && String(strength.value).trim() !== "") {
    written.push(`${strength.value} ${strength.unit || ""}`.trim());
  }
  const form = validation.form || {};
  if (form.written) written.push(formText(form.written));

  const product = validation.product || null;
  const suggestion = product
    ? [product.name, product.strength || "", product.form ? formText(product.form) : ""].filter(Boolean).join(" · ")
    : "";

  const why = (validation.downgrades || []).filter(Boolean);
  const whyText = why.length ? why.join(" · ") : (validation.note || "");

  const lines = [];
  if (written.length) {
    lines.push(`<div class="review-line"><span class="review-label">المكتوب:</span> <span>${escapeHtml(written.join(" · "))}</span></div>`);
  }
  if (suggestion) {
    lines.push(`<div class="review-line"><span class="review-label">المنتج في القاعدة:</span> <span>${escapeHtml(suggestion)}</span></div>`);
  }
  if (whyText) {
    lines.push(`<div class="review-why">${escapeHtml(whyText)}</div>`);
  }
  return `<div class="review-box"><div class="review-title">راجع الاسم</div>${lines.join("")}</div>`;
}

function badge(validation, confidence) {
  const map = {
    in_db: ["ok", "موجود في القاعدة"],
    review: ["review", "راجع الاسم"],
    not_in_db: ["missing", "مش موجود في القاعدة"],
    reading_error: ["low", "خطأ قراءة"],
    db_unavailable: ["missing", "القاعدة مش متاحة"],
  };
  const [cls, text] = map[validation.status] || ["missing", validation.status];
  const confidenceText = confidence === "high"
    ? "متأكد"
    : confidence === "medium" ? "ثقة متوسطة" : confidence === "low" ? "ثقة منخفضة" : "راجع";
  const confidenceClass = confidence === "high" ? "ok" : confidence === "low" ? "low" : "review";
  return `<span class="verify-cell"><span class="badge db ${cls}" title="مطابقة الاسم في قاعدة الأدوية">${text}</span>`
    + `<span class="badge conf ${confidenceClass}" title="ثقة قراءة النص من الصورة">${confidenceText}</span></span>`;
}

function cell(value) {
  return value ? escapeHtml(value) : '<span class="empty">-</span>';
}

/* جمع «قراءة» بالعربي: ١ قراءة، ٢ قراءتين، ٣-١٠ قراءات، وأكتر من كده قراءة */
function readingsWord(count) {
  const value = Number(count) || 0;
  if (value === 1) return "قراءة واحدة";
  if (value === 2) return "قراءتين";
  if (value >= 3 && value <= 10) return "قراءات";
  return "قراءة";
}

function render(result) {
  const providers = result.providers || [];
  const failed = providers.filter((provider) => !provider.ok);
  const note = [];
  note.push(`النتيجة من ${ltr(result.stats.providers_ok)} ${readingsWord(result.stats.providers_ok)}`);
  if (failed.length) note.push(`${ltr(failed.length)} ${readingsWord(failed.length)} مش ردّت`);
  if (result.cached) note.push("فيه قراءة جاية من الكاش");
  const reviewCount = result.medicines.filter((row) => (row.validation || {}).status === "review").length;
  if (reviewCount) {
    note.push(`${ltr(reviewCount)} ${reviewCount === 1 ? "سطر محتاج" : "سطور محتاجة"} مراجعة`);
  }
  $("provider-note").innerHTML = `${note.join(" · ")}.`;

  renderSummary(result);

  const wrap = $("table-wrap");
  if (!result.medicines.length) {
    wrap.innerHTML = '<p class="hint">مفيش دوا اتفق عليه. كل السطور اللي اتقرت موجودة تحت في «مش مقروء».</p>';
  } else {
    // عمود فاضي في كل السطور مش بيتعرض كعمود، بس بنقول تحت الجدول أي خانات
    // مفيش فيها قراءة، عشان مفيش حاجة تختفي في الخفا.
    const emptyFields = FIELDS.filter((field) => field !== "name"
      && result.medicines.every((row) => !String(row[field] || "").trim()));
    const shownFields = FIELDS.slice(1).filter((field) => !emptyFields.includes(field));
    const emptyNote = $("table-empty-fields");
    if (emptyFields.length) {
      emptyNote.textContent = `الخانات دي مفيش فيها قراءة في الصفحة دي (مش موجودة أو مش مقروءة): ${emptyFields.map((field) => FIELD_LABELS[field]).join("، ")}.`;
      emptyNote.hidden = false;
    } else {
      emptyNote.hidden = true;
    }
    const head = `<thead><tr><th>${FIELD_LABELS.name}</th>${shownFields.map((field) => `<th>${FIELD_LABELS[field]}</th>`).join("")}<th>التحقق</th><th></th></tr></thead>`;
    const rows = result.medicines.map((row, index) => {
      const validation = row.validation || {};
      const isReview = validation.status === "review";
      // في حالة «راجع الاسم» مفيش قايمة مرشحين تحت الاسم: مرشح بتركيز مختلف
      // (KETOFAN 200 SR تحت سطر 50 mg Supp) بيلخبط الصيدلي بدل ما يساعده،
      // والمنتج اللي في القاعدة بيتعرض في صندوق المراجعة.
      const candidates = isReview ? "" : (validation.candidates || [])
        .slice(0, 3)
        .map((candidate) => `<li>${escapeHtml(candidate.name)} ${escapeHtml(candidate.strength || "")} · ${ltr(Math.round(candidate.score * 100) + "%")}</li>`)
        .join("");
      const readName = row.read_name && row.read_name !== row.name
        ? `<div class="read-name">اتقرا: ${escapeHtml(row.read_name)}</div>`
        : "";
      // في review السطر نفسه بيبقى في صندوق المراجعة، فمفيش داعي يتكرر
      const rowNote = row.note && !isReview ? `<div class="row-note">${escapeHtml(row.note)}</div>` : "";
      const mainRow = `<tr>
        <td data-label="${FIELD_LABELS.name}">${cell(row.name)}${readName}${candidates ? `<ul class="candidates">${candidates}</ul>` : ""}</td>
        ${shownFields.map((field) => `<td data-label="${FIELD_LABELS[field]}">${cell(row[field])}</td>`).join("")}
        <td data-label="التحقق">${badge(validation, row.confidence)}${rowNote}</td>
        <td class="actions"><button class="small" type="button" data-correct="${index}">صحّح</button></td>
      </tr>`;
      const reviewRow = isReview
        ? `<tr class="review-row"><td colspan="${2 + shownFields.length}">${reviewBox(validation)}</td></tr>`
        : "";
      return mainRow + reviewRow;
    }).join("");
    wrap.innerHTML = `<table>${head}<tbody>${rows}</tbody></table>`;
    wrap.querySelectorAll("[data-correct]").forEach((button) => {
      button.addEventListener("click", () => openCorrection(Number(button.dataset.correct)));
    });
  }

  const unclearList = $("unclear-list");
  unclearList.innerHTML = "";
  if (!result.unclear.length) {
    unclearList.innerHTML = '<li><span class="reason">مفيش حاجة مش مقروءة في القراءة دي.</span></li>';
  }
  result.unclear.forEach((item) => {
    const readings = Object.entries(item.readings || {})
      .map(([provider, value]) => `${escapeHtml(engineName(provider))}: ${escapeHtml(scrubVendors(value || "-"))}`)
      .join(" · ");
    const li = document.createElement("li");
    li.innerHTML = `<div class="text" dir="auto">${escapeHtml(item.text)}</div>
      <div class="reason"><span class="reason-label">السبب:</span> ${escapeHtml(item.reason)}</div>
      ${readings ? `<div class="readings">${readings}</div>` : ""}`;
    unclearList.appendChild(li);
  });

  const feedbackList = $("feedback-list");
  feedbackList.innerHTML = "";
  if (!(result.feedback || []).length) {
    feedbackList.innerHTML = '<li><span class="reason">مفيش اقتراحات إضافية من قاعدة الأدوية في القراءة دي.</span></li>';
  }
  (result.feedback || []).forEach((item) => {
    const li = document.createElement("li");
    li.innerHTML = `<div class="text">${escapeHtml(item.title)}</div>
      <div class="reason">${escapeHtml(item.detail)}</div>`;
    feedbackList.appendChild(li);
  });


  const providerList = $("provider-list");
  providerList.innerHTML = "";
  providers.forEach((provider) => {
    const li = document.createElement("li");
    const kind = provider.ok ? "" : ` · ${ERROR_KIND_LABELS[provider.error_kind] || ERROR_KIND_LABELS.unknown}`;
    li.innerHTML = `<span class="name">${ltr(engineName(provider.name))}</span>
      <span class="meta">${provider.ok ? "ردّ" : "فشل"}${kind} · ${ltr(provider.latency_ms + " ms")}</span>
      ${provider.error ? `<div class="reason">${escapeHtml(scrubVendors(provider.error))}</div>` : ""}`;
    providerList.appendChild(li);
  });

  $("result-notes").textContent = (result.notes || []).join(" / ");

  const rawBox = $("raw-replies");
  rawBox.innerHTML = "";
  const rawEntries = Object.entries(result.raw_replies || {});
  show("raw-empty", rawEntries.length === 0);
  rawEntries.forEach(([provider, text]) => {
    const details = document.createElement("details");
    details.innerHTML = `<summary>الرد الخام من ${escapeHtml(engineName(provider))}</summary><pre dir="ltr">${escapeHtml(scrubVendors(text))}</pre>`;
    rawBox.appendChild(details);
  });
}

/* ملخّص النتيجة: تلات حاجات منفصلة — مطابقة القاعدة، ثقة القراءة، واللي مش مقروء.
   المقصود إن المستخدم يشوف بسرعة إيه اللي القاعدة أكدته، وإن ثقة القراءة حاجة تانية. */
function renderSummary(result) {
  const box = $("table-summary");
  const legend = $("summary-legend");
  const rows = result.medicines || [];
  if (!rows.length) {
    box.hidden = true;
    legend.hidden = true;
    return;
  }

  const dbCount = (status) => rows.filter((row) => (row.validation || {}).status === status).length;
  const confCount = (value) => rows.filter((row) => row.confidence === value).length;

  const chip = (label, value) => `<li><b>${ltr(value)}</b> ${escapeHtml(label)}</li>`;
  const group = (kind, title, chips) => {
    const items = chips.filter((item) => item.value > 0);
    const body = items.length
      ? `<ul>${items.map((item) => chip(item.label, item.value)).join("")}</ul>`
      : '<p class="empty-line">مفيش حاجة هنا.</p>';
    return `<div class="group ${kind}"><h3>${escapeHtml(title)}</h3>${body}</div>`;
  };

  box.innerHTML = [
    group("db", "مطابقة القاعدة", [
      { label: "موجود في القاعدة", value: dbCount("in_db") },
      { label: "محتاج مراجعة", value: dbCount("review") },
      { label: "مش موجود", value: dbCount("not_in_db") },
    ]),
    group("read", "ثقة قراءة النص", [
      { label: "متأكد", value: confCount("high") },
      { label: "راجع", value: confCount("medium") },
      { label: "ثقة منخفضة", value: confCount("low") },
    ]),
    group("unclear", "مش مقروء", [
      { label: "سطر أو كلمة محتاجة تأكيد", value: (result.unclear || []).length },
    ]),
  ].join("");
  box.hidden = false;
  legend.hidden = false;
}

/* ---------- التصحيح ---------- */

function openCorrection(index) {
  const row = state.result.medicines[index];
  const container = $("correct-rows");
  container.innerHTML = "";
  const line = document.createElement("div");
  line.className = "correct-line";
  line.dataset.index = String(index);
  line.innerHTML = `<div class="grid">${FIELDS.map((field) => `
    <label class="field"><span>${FIELD_LABELS[field]}</span>
      <input data-field="${field}" value="${escapeHtml(row[field] || "")}" />
    </label>`).join("")}</div>`;
  container.appendChild(line);
  show("step-correct", true);
  $("correction-status").textContent = "";
  $("step-correct").scrollIntoView({ behavior: "smooth" });
}

async function saveCorrection() {
  if (!state.result) return;
  const medicines = state.result.medicines.map((row) => ({ ...row }));
  document.querySelectorAll(".correct-line").forEach((line) => {
    const index = Number(line.dataset.index);
    line.querySelectorAll("input[data-field]").forEach((input) => {
      medicines[index][input.dataset.field] = input.value.trim();
    });
  });

  const payload = {
    image_id: state.result.image_id,
    corrected_result: {
      medicines: medicines.map((row) => Object.fromEntries(FIELDS.map((field) => [field, row[field] || ""]))),
      unclear: state.result.unclear.map((item) => item.text),
      notes: (state.result.notes || []).join(" / "),
    },
    consent: $("consent").value,
  };

  const status = $("correction-status");
  const button = $("save-correction");
  status.textContent = "بنحفظ…";
  button.disabled = true;
  try {
    const response = await fetch("/api/v1/corrections", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await readJson(response);
    if (!response.ok) {
      const detail = body && body.detail;
      status.textContent = (detail && (detail.message || detail)) || "التصحيح ما اتحفظش. جرّب تاني.";
      return;
    }
    status.innerHTML = `اتحفظ ${ltr(body.id)} · عدد الفروق: ${ltr(body.diff.length)}`;
    show("step-correct", false);
  } catch (error) {
    status.textContent = "مش قادرين نوصل للسيرفر. التصحيح ما اتحفظش.";
  } finally {
    button.disabled = false;
  }
}

/* ---------- ربط الأحداث ---------- */

$("drop").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", (event) => onFile(event.target.files[0]));
$("drop").addEventListener("dragover", (event) => event.preventDefault());
$("drop").addEventListener("drop", (event) => {
  event.preventDefault();
  const files = Array.from(event.dataTransfer.files || []);
  if (files.length > 1) {
    setError("صورة واحدة بس في المرة.");
    return;
  }
  onFile(files[0]);
});
$("read-btn").addEventListener("click", () => runRead(false));
$("quality-continue").addEventListener("click", () => runRead(true));
$("quality-retry").addEventListener("click", () => $("file").click());
$("retry-btn").addEventListener("click", () => runRead(state.lastAllowLowQuality));
$("cancel-btn").addEventListener("click", () => {
  if (state.controller) state.controller.abort();
});
$("error-reset").addEventListener("click", () => $("file").click());
$("reset-btn").addEventListener("click", () => {
  state.file = null;
  state.prepared = null;
  state.result = null;
  resetSteps();
  show("preview-wrap", false);
  setError("");
  $("file").value = "";
});
$("save-correction").addEventListener("click", saveCorrection);
$("cancel-correction").addEventListener("click", () => show("step-correct", false));

/* ---------- الوضع الليلي ---------- */

const THEME_KEY = "roshtaty-theme";

function applyTheme(theme) {
  const root = document.documentElement;
  if (theme === "dark" || theme === "light") {
    root.dataset.theme = theme;
  } else {
    delete root.dataset.theme;
  }
  const button = $("theme-toggle");
  if (button) {
    const isDark = theme === "dark"
      || (!theme && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
    button.setAttribute("aria-pressed", isDark ? "true" : "false");
    button.title = isDark ? "الوضع النهاري" : "الوضع الليلي";
  }
}

(function initTheme() {
  let saved = null;
  try {
    saved = localStorage.getItem(THEME_KEY);
  } catch (error) {
    saved = null;
  }
  applyTheme(saved);
  const button = $("theme-toggle");
  if (!button) return;
  button.addEventListener("click", () => {
    const root = document.documentElement;
    const current = root.dataset.theme
      || (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next);
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch (error) {
      /* التخزين مقفول: الوضع بيتطبق على الصفحة الحالية بس */
    }
  });
})();

loadHealth();
