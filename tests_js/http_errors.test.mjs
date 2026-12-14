// اختبارات ترجمة أخطاء الـHTTP لرسائل مفهومة. بتشتغل بـ node --test، من غير
// متصفح ولا سيرفر: الدالة اللي بتترجم الردود بتتستدعى بمدخلات جاهزة.
//
//   node --test tests_js/
//
// الاختبارات دي بتغطي حالات اتلقطت في فحص الواجهة (Chrome headless):
// رد 500 بـHTML، رد 200 بجسم ناقص، رد 200 بجسم مش JSON، 422 وضوء، 502.

import test from "node:test";
import assert from "node:assert/strict";

import { describeHttpFailure, MISSING_BODY_KEYS } from "../web/http-errors.js";

test("500 برد JSON: رسالة السيرفر نفسه، مش رسالة شبكة", () => {
  const failure = describeHttpFailure({
    status: 500,
    ok: false,
    contentType: "application/json",
    text: JSON.stringify({ detail: { code: "boom", message: "حصل خطأ داخلي" } }),
  });
  assert.equal(failure.title, "خطأ في السيرفر");
  assert.equal(failure.message, "حصل خطأ داخلي");
  assert.ok(!failure.message.includes("نوصل للسيرفر"));
});

test("500 برد HTML: رسالة نظيفة والـHTML في التفاصيل بس", () => {
  const html = "<html><body><h1>Internal Server Error</h1></body></html>";
  const failure = describeHttpFailure({ status: 500, ok: false, contentType: "text/html", text: html });
  assert.equal(failure.title, "خطأ في السيرفر");
  assert.ok(!failure.message.includes("<html"), `الرسالة فيها HTML: ${failure.message}`);
  assert.ok(failure.detail.includes("Internal Server Error"));
});

test("200 بجسم ناقص: بيقول إن الرد ناقص، مش إن السيرفر واقع", () => {
  const body = { image_id: "x", medicines: [], unclear: [] };
  const failure = describeHttpFailure({
    status: 200,
    ok: true,
    contentType: "application/json",
    text: JSON.stringify(body),
  });
  assert.equal(failure.kind, "incomplete");
  assert.ok(!failure.message.includes("نوصل للسيرفر"));
  for (const key of ["providers", "stats"]) {
    assert.ok(failure.message.includes(key) || failure.detail.includes(key), `مفيش ذكر لـ${key}`);
  }
  assert.deepEqual(MISSING_BODY_KEYS.filter((key) => !(key in body)).sort(), ["providers", "stats"]);
});

test("200 بجسم مش JSON: رد غير مفهوم مش مشكلة شبكة", () => {
  const failure = describeHttpFailure({
    status: 200,
    ok: true,
    contentType: "application/json",
    text: '{"medicines": [{"name": "Pan',
  });
  assert.equal(failure.kind, "unreadable");
  assert.ok(!failure.message.includes("نوصل للسيرفر"));
});

test("422 فحص وضوء: بيوصّل أسباب السيرفر وبيرجّع نوع quality", () => {
  const failure = describeHttpFailure({
    status: 422,
    ok: false,
    contentType: "application/json",
    text: JSON.stringify({
      detail: {
        code: "low_quality",
        message: "الصورة مش واضحة",
        warnings: [{ code: "no_ink", message: "مفيش كتابة واضحة" }],
        metrics: { ink_ratio: 0 },
        can_continue: true,
      },
    }),
  });
  assert.equal(failure.kind, "quality");
  assert.equal(failure.title, "الصورة مش واضحة");
  assert.ok(failure.items.includes("مفيش كتابة واضحة"));
});

test("502: كل provider بسبب لوحده", () => {
  const failure = describeHttpFailure({
    status: 502,
    ok: false,
    contentType: "application/json",
    text: JSON.stringify({
      detail: {
        code: "all_providers_failed",
        message: "خطأ في الخدمة",
        providers: [
          { name: "gemini", ok: false, error_kind: "quota", error: "429" },
          { name: "groq", ok: false, error_kind: "parse", error: "bad json" },
        ],
      },
    }),
  });
  assert.equal(failure.kind, "http");
  assert.equal(failure.items.length, 2);
  assert.ok(failure.items[0].includes("gemini"));
});

test("انقطاع الشبكة: النوع network برسالة مختلفة", () => {
  const failure = describeHttpFailure({ network: true, error: "Failed to fetch" });
  assert.equal(failure.kind, "network");
  assert.ok(failure.message.includes("السيرفر"));
});
