/* ترجمة ردود /api/v1/read لأخطاء مفهومة للمستخدم.
 *
 * المشكلة اللي الملف ده بيحلها: قبل كده أي استثناء في العرض (رد 200 بجسم
 * ناقص، أو جسم مش JSON) كان بيقع في catch العام ويطلع للمستخدم
 * «مش قادرين نوصل للسيرفر»، وده غلط - السيرفر رد فعلًا، والمشكلة في الرد نفسه.
 *
 * الدالة هنا pure: بتاخد نص الرد وحالته وبترجّع { kind, title, message, items,
 * detail }، فبتتختبر من غير متصفح (tests_js/http_errors.test.mjs).
 *
 * في المتصفح بتتحمّل كـ <script> قبل app.js (بتعرّف window.describeHttpFailure)،
 * وفي node بتتصدّر عبر module.exports.
 */

(function (root) {
  "use strict";

  // الحقول اللي الواجهة محتاجاها عشان ترسم النتيجة. أي واحد ناقص = رد ناقص.
  var MISSING_BODY_KEYS = ["medicines", "unclear", "providers", "stats"];

  var ERROR_KIND_LABELS = {
    quota: "حد الاستخدام خلص",
    network: "مشكلة في الشبكة",
    service: "خطأ في الخدمة",
    key: "المفتاح مش مظبوط",
    request: "الطلب نفسه مرفوض",
    parse: "الرد جه بشكل مش مفهوم",
    unknown: "خطأ غير معروف",
  };

  function safeParse(text) {
    if (typeof text !== "string" || !text.trim()) return null;
    try {
      return JSON.parse(text);
    } catch (error) {
      return null;
    }
  }

  function looksLikeHtml(text) {
    return typeof text === "string" && /^\s*<(?:!doctype|html|body|head|h1)/i.test(text);
  }

  function detailMessage(body) {
    if (!body || typeof body !== "object") return "";
    var detail = body.detail !== undefined ? body.detail : body;
    if (typeof detail === "string") return detail;
    if (detail && typeof detail === "object") return detail.message || "";
    return "";
  }

  function networkFailure(error) {
    return {
      kind: "network",
      title: "مش قادرين نوصل للسيرفر",
      message: "اتأكد إن السيرفر شغال (uvicorn app.main:app) وإن النت شغال، وجرّب تاني.",
      items: [],
      detail: error ? String(error) : "",
    };
  }

  function describeHttpFailure(input) {
    var options = input || {};
    if (options.network) return networkFailure(options.error);

    var status = Number(options.status) || 0;
    var text = typeof options.text === "string" ? options.text : "";
    var body = safeParse(text);

    // --- ردود 2xx: المشكلة في الرد نفسه مش في الاتصال ---
    if (options.ok) {
      if (body === null) {
        return {
          kind: "unreadable",
          title: "رد غير مفهوم من السيرفر",
          message: "السيرفر رد بحاجة مش JSON. جرّب تاني، ولو بتتكرر ده عيب في السيرفر مش في جهازك.",
          items: [],
          detail: text.slice(0, 800),
        };
      }
      if (typeof body !== "object" || Array.isArray(body)) {
        return {
          kind: "unreadable",
          title: "رد غير مفهوم من السيرفر",
          message: "السيرفر رد بشكل مش متوقع. جرّب تاني، ولو بتتكرر ده عيب في السيرفر.",
          items: [],
          detail: text.slice(0, 800),
        };
      }
      var missing = MISSING_BODY_KEYS.filter(function (key) {
        return !(key in body);
      });
      if (missing.length) {
        return {
          kind: "incomplete",
          title: "رد ناقص من السيرفر",
          message: "السيرفر رد 200 بس الرد ناقص (" + missing.join(", ") + "). جرّب تاني، ولو بتتكرر ده عيب في السيرفر.",
          items: [],
          detail: text.slice(0, 800),
        };
      }
      return null;
    }

    var detail = body && body.detail !== undefined ? body.detail : body;
    var message = detailMessage(body);

    if (status === 422) {
      if (detail && detail.code === "low_quality") {
        return {
          kind: "quality",
          title: "الصورة مش واضحة",
          message: message || "السيرفر رفض الصورة قبل ما يقراها.",
          items: (detail.warnings || []).map(function (warning) {
            return warning.message || warning.code;
          }),
          metrics: detail.metrics || null,
          canContinue: detail.can_continue === true,
          detail: "",
        };
      }
      return {
        kind: "http",
        title: "الصورة مرفوضة",
        message: message || "الصيغة أو الحجم أو أبعاد الصورة مش مقبولين.",
        items: [],
        detail: detail && detail.details ? JSON.stringify(detail.details, null, 2) : "",
      };
    }

    if (status === 413) {
      return {
        kind: "http",
        title: "الصورة كبيرة",
        message: message || "الصورة أكبر من الحد المسموح. صغّرها أو صوّر بجودة أقل.",
        items: [],
        detail: "",
      };
    }

    if (status === 502) {
      var providers = (detail && detail.providers) || [];
      var nameOf = typeof options.nameOf === "function" ? options.nameOf : function (name) { return name; };
      return {
        kind: "http",
        title: "مفيش قراءة وصلت",
        message: message || "كل القراءات فشلت في الصورة دي.",
        items: providers.map(function (provider) {
          var kind = ERROR_KIND_LABELS[provider.error_kind] || ERROR_KIND_LABELS.unknown;
          return nameOf(provider.name) + ": " + kind + (provider.error ? " (" + provider.error + ")" : "");
        }),
        detail: providers.length ? JSON.stringify(providers, null, 2) : "",
      };
    }

    if (status === 503) {
      return {
        kind: "http",
        title: "مفيش مزوّد متظبط",
        message: message || "ضيف مفتاح واحد على الأقل في .env، أو خلي MOCK_MODE=auto عشان تجرب من غير مفاتيح.",
        items: [],
        detail: "",
      };
    }

    if (status === 504) {
      return {
        kind: "http",
        title: "القراءة خدت وقت أطول من المسموح",
        message: message || "جرّب تاني، ولو بتتكرر شوف TOTAL_TIMEOUT_S في .env.",
        items: [],
        detail: "",
      };
    }

    if (status >= 500) {
      return {
        kind: "http",
        title: "خطأ في السيرفر",
        message: looksLikeHtml(text) || !message
          ? "السيرفر رجّع خطأ داخلي. جرّب تاني، ولو بتتكرر ده عيب في السيرفر."
          : message,
        items: [],
        detail: text.slice(0, 800),
      };
    }

    return {
      kind: "http",
      title: "الطلب ما نجحش",
      message: message || "السيرفر رجّع " + status + ".",
      items: [],
      detail: text.slice(0, 800),
    };
  }

  // تصدير صريح لكل اسم (مش كائن واحد) عشان node يقدر يعمل named import في
  // tests_js/http_errors.test.mjs، وفي نفس الوقت المتصفح يلاقي الدوال على window.
  if (typeof module !== "undefined" && module.exports) {
    module.exports.describeHttpFailure = describeHttpFailure;
    module.exports.MISSING_BODY_KEYS = MISSING_BODY_KEYS;
    module.exports.ERROR_KIND_LABELS = ERROR_KIND_LABELS;
    module.exports.safeParse = safeParse;
  }
  if (root) {
    root.describeHttpFailure = describeHttpFailure;
    root.MISSING_BODY_KEYS = MISSING_BODY_KEYS;
    root.ERROR_KIND_LABELS = ERROR_KIND_LABELS;
    root.safeParse = safeParse;
  }
})(typeof window !== "undefined" ? window : null);
