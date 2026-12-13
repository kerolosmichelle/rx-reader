/* روشتي - صفحة واحدة. تجهيز الصورة وفحص الوضوء في المتصفح قبل أي استدعاء API. */

const MAX_MB = 10;
const MAX_SIDE = 1600;
const JPEG_QUALITY = 0.85;
const SLOW_HINT_AFTER_S = 20;

// حدود بوابة الوضوء. لازم تتزامن مع الباك اند (app/core/image.py) وإلا الواجهة
// هتقول للمستخدم حاجة والخدمة تعمل حاجة تانية. المعايرة (2026-12-13):
// ink_contrast >= 45، ink_ratio >= 0.004، paper_luma 100-246، clipped <= 0.24،
// blur >= 80. الانعكاس (glare) بقى تحذير مش رفض.
const QUALITY = {
  blurMin: 80,
  inkContrastMin: 45,
  inkRatioMin: 0.004,
  paperLumaMin: 100,
  paperLumaMax: 246,
  clippedMax: 0.24,
  glareWarnRatio: 0.04,
};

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

const QUALITY_LABELS = {
  blurry: "الصورة مهزوزة أو مش واضحة",
  too_dark: "الإضاءة ضعيفة",
  too_bright: "الإضاءة قوية أوي",
  glare: "فيه انعكاس على الورق",
  low_contrast: "تباين الحبر مع الورق ضعيف",
  ink_flat: "تباين الحبر مع الورق ضعيف",
  ink_sparse: "الحبر قليل أوي في الصفحة، اتأكد إنها صفحة روشتة",
  clipped: "فيه أجزاء محروقة (أبيض أو أسود زيادة)",
  paper_luma: "لون الورق نفسه بعيد عن المدى المقبول",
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
    parts.push(`القراءات شغالة على: ${providers.map((provider) => provider.name).join("، ")}.`);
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

/* عتبة أوتسو: بتفصل الحبر عن الورق من هيستوجرام الصورة نفسها، فالتباين
   بيتقاس على الحبر مش على الورق (زي الباك اند). */
function otsuThreshold(histogram, total) {
  let sumAll = 0;
  for (let value = 0; value < 256; value += 1) sumAll += value * histogram[value];
  let sumBackground = 0;
  let weightBackground = 0;
  let best = 0;
  let bestVariance = -1;
  for (let value = 0; value < 256; value += 1) {
    weightBackground += histogram[value];
    if (!weightBackground) continue;
    const weightForeground = total - weightBackground;
    if (!weightForeground) break;
    sumBackground += value * histogram[value];
    const meanBackground = sumBackground / weightBackground;
    const meanForeground = (sumAll - sumBackground) / weightForeground;
    const between = weightBackground * weightForeground * (meanBackground - meanForeground) ** 2;
    if (between > bestVariance) {
      bestVariance = between;
      best = value;
    }
  }
  return best;
}

function qualityCheck(canvas) {
  const small = grayscale(canvas);
  const blur = laplacianVariance(small);
  const histogram = histogramOf(small.gray);
  const total = small.gray.length;
  const threshold = otsuThreshold(histogram, total);

  let inkCount = 0;
  let inkSum = 0;
  let paperCount = 0;
  let paperSum = 0;
  for (let value = 0; value < 256; value += 1) {
    const count = histogram[value];
    if (!count) continue;
    if (value < threshold) {
      inkCount += count;
      inkSum += value * count;
    } else {
      paperCount += count;
      paperSum += value * count;
    }
  }

  const paperLuma = paperCount ? paperSum / paperCount : 0;
  const inkLuma = inkCount ? inkSum / inkCount : 0;
  const inkRatio = inkCount / total;
  const inkContrast = paperLuma - inkLuma;
  let blown = 0;
  for (let value = 250; value < 256; value += 1) blown += histogram[value];
  let crushed = 0;
  for (let value = 0; value <= 5; value += 1) crushed += histogram[value];
  const glare = blown / total;
  const clipped = (blown + crushed) / total;

  const blocking = [];
  const warnings = [];
  if (blur < QUALITY.blurMin) blocking.push({ code: "blurry" });
  if (paperLuma < QUALITY.paperLumaMin) blocking.push({ code: "too_dark" });
  else if (paperLuma > QUALITY.paperLumaMax) blocking.push({ code: "too_bright" });
  if (inkRatio < QUALITY.inkRatioMin) blocking.push({ code: "ink_sparse" });
  if (inkContrast < QUALITY.inkContrastMin) blocking.push({ code: "ink_flat" });
  if (clipped > QUALITY.clippedMax) blocking.push({ code: "clipped" });
  // الانعكاس تحذير بس: مش بيمنع القراءة
  if (glare > QUALITY.glareWarnRatio) warnings.push({ code: "glare" });

  return {
    passed: blocking.length === 0,
    blocking,
    warnings,
    metrics: {
      blur_variance: Math.round(blur),
      paper_luma: Math.round(paperLuma),
      ink_luma: Math.round(inkLuma),
      ink_ratio: Number(inkRatio.toFixed(4)),
      ink_contrast: Math.round(inkContrast),
      clipped: Number(clipped.toFixed(4)),
      glare_ratio: Number(glare.toFixed(4)),
    },
  };
}

function qualityReasonList(items) {
  return items
    .map((item) => `<li>${escapeHtml(QUALITY_LABELS[item.code] || item.code)}</li>`)
    .join("");
}

function describeQualityMetrics(metrics) {
  if (!metrics) return "";
  const parts = [];
  if (metrics.ink_contrast !== undefined) parts.push(`تباين الحبر ${ltr(metrics.ink_contrast)}`);
  if (metrics.ink_ratio !== undefined) parts.push(`نسبة الحبر ${ltr(metrics.ink_ratio)}`);
  if (metrics.paper_luma !== undefined) parts.push(`لون الورق ${ltr(metrics.paper_luma)}`);
  if (metrics.blur_variance !== undefined) parts.push(`الحدّة ${ltr(metrics.blur_variance)}`);
  if (metrics.clipped !== undefined) parts.push(`أجزاء محروقة ${ltr(metrics.clipped)}`);
  if (metrics.glare_ratio !== undefined) parts.push(`الانعكاس ${ltr(Number(metrics.glare_ratio).toFixed(2))}`);
  return parts.join(" · ");
}

/* ---------- الرفع والقراءة ---------- */

function setError(message) {
  const node = $("upload-error");
  node.textContent = message;
  node.hidden = !message;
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

    const quality = qualityCheck(canvas);
    state.quality = quality;

    // الرفض (blocking) بس هو اللي بيفتح كارت «الصورة مش واضحة». التحذيرات
    // (زي الانعكاس) بتتعرض كملاحظة والمستخدم بيكمّل عادي.
    const note = $("quality-note");
    if (quality.warnings.length) {
      note.innerHTML = `تحذير (مش مانع): ${quality.warnings.map((item) => escapeHtml(QUALITY_LABELS[item.code] || item.code)).join("، ")}.`;
      note.hidden = false;
    } else {
      note.hidden = true;
    }

    if (!quality.passed) {
      $("quality-reasons").innerHTML = qualityReasonList(quality.blocking);
      $("quality-metrics").innerHTML = describeQualityMetrics(quality.metrics);
      show("step-quality", true);
    } else {
      show("step-quality", false);
    }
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
    item.innerHTML = `<span class="name">${ltr(name)}</span><span class="dot">بنسأل…</span>`;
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
      showError(describeFailure(response.status, body));
      return;
    }

    state.result = body;
    (body.providers || []).forEach((provider) => markProviderRow(provider.name, provider.ok));
    render(body);
    show("step-loading", false);
    show("step-result", true);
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

function describeFailure(status, body) {
  const detail = body && body.detail !== undefined ? body.detail : body;
  const message = typeof detail === "string" ? detail : (detail && detail.message) || "";

  if (status === 422) {
    if (detail && detail.code === "low_quality") {
      return {
        title: "الصورة مش واضحة",
        message: "السيرفر رفض الصورة قبل ما يقراها. صوّر تاني في نور أحسن، أو كمّل على مسؤوليتك.",
        items: (detail.warnings || []).map((warning) => QUALITY_LABELS[warning.code] || warning.code),
        detail: describeQualityMetrics(detail.metrics),
      };
    }
    return {
      title: "الصورة مرفوضة",
      message: message || "الصيغة أو الحجم أو أبعاد الصورة مش مقبولين.",
      detail: detail && detail.details ? JSON.stringify(detail.details, null, 2) : "",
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
        return `${provider.name}: ${kind}${provider.error ? ` (${provider.error})` : ""}`;
      }),
      detail: providers.length ? JSON.stringify(providers, null, 2) : "",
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

function badge(validation, confidence) {
  const map = {
    in_db: ["ok", "موجود في القاعدة"],
    review: ["review", "محتاج مراجعة"],
    not_in_db: ["missing", "مش موجود في القاعدة"],
    reading_error: ["low", "خطأ قراءة"],
    db_unavailable: ["missing", "القاعدة مش متاحة"],
  };
  const [cls, text] = map[validation.status] || ["missing", validation.status];
  const confidenceText = confidence === "high" ? "متأكد" : confidence === "low" ? "ثقة منخفضة" : "راجع";
  const confidenceClass = confidence === "high" ? "ok" : confidence === "low" ? "low" : "review";
  return `<span class="badge ${cls}">${text}</span> <span class="badge ${confidenceClass}">${confidenceText}</span>`;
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
  $("provider-note").innerHTML = `${note.join(" · ")}.`;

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
      const candidates = (row.validation.candidates || [])
        .slice(0, 3)
        .map((candidate) => `<li>${escapeHtml(candidate.name)} ${escapeHtml(candidate.strength || "")} · ${ltr(Math.round(candidate.score * 100) + "%")}</li>`)
        .join("");
      const readName = row.read_name && row.read_name !== row.name
        ? `<div class="read-name">اتقرا: ${escapeHtml(row.read_name)}</div>`
        : "";
      const rowNote = row.note ? `<div class="row-note">${escapeHtml(row.note)}</div>` : "";
      return `<tr>
        <td data-label="${FIELD_LABELS.name}">${cell(row.name)}${readName}${candidates ? `<ul class="candidates">${candidates}</ul>` : ""}</td>
        ${shownFields.map((field) => `<td data-label="${FIELD_LABELS[field]}">${cell(row[field])}</td>`).join("")}
        <td data-label="التحقق">${badge(row.validation, row.confidence)}${rowNote}</td>
        <td class="actions"><button class="small" type="button" data-correct="${index}">صحّح</button></td>
      </tr>`;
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
      .map(([provider, value]) => `${escapeHtml(provider)}: ${escapeHtml(value || "-")}`)
      .join(" · ");
    const li = document.createElement("li");
    li.innerHTML = `<div class="text" dir="auto">${escapeHtml(item.text)}</div>
      <div class="reason">${escapeHtml(item.reason)}</div>
      ${readings ? `<div class="readings">${readings}</div>` : ""}`;
    unclearList.appendChild(li);
  });

  const feedbackList = $("feedback-list");
  feedbackList.innerHTML = "";
  if (!(result.feedback || []).length) {
    feedbackList.innerHTML = '<li><span class="reason">مفيش حاجة محتاجة مراجعة في القراءة دي.</span></li>';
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
    li.innerHTML = `<span class="name">${ltr(provider.name)}</span>
      <span class="meta">${provider.ok ? "ردّ" : "فشل"}${kind} · ${ltr(provider.latency_ms + " ms")}</span>
      ${provider.error ? `<div class="reason">${escapeHtml(provider.error)}</div>` : ""}`;
    providerList.appendChild(li);
  });

  $("result-notes").textContent = (result.notes || []).join(" / ");

  const rawBox = $("raw-replies");
  rawBox.innerHTML = "";
  const rawEntries = Object.entries(result.raw_replies || {});
  show("raw-empty", rawEntries.length === 0);
  rawEntries.forEach(([provider, text]) => {
    const details = document.createElement("details");
    details.innerHTML = `<summary>رد ${escapeHtml(provider)} الخام</summary><pre dir="ltr">${escapeHtml(text)}</pre>`;
    rawBox.appendChild(details);
  });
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

loadHealth();
