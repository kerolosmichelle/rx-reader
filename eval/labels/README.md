# ملفات الإجابة المرجعية

كل صورة في `eval/images/` ليها ملف هنا بنفس الاسم، وفيه الإجابة الصح.

```json
{
  "image": "rx-0001.jpg",
  "group": "printed",
  "label": {
    "medicines": [
      {"name": "Augmentin", "strength": "1 gm", "form": "Tab",
       "dose": "1 tablet", "frequency": "1-0-1", "duration": "7 days"}
    ],
    "unclear": ["Dr. name"],
    "notes": "after food"
  }
}
```

- `group` واحدة من `printed` أو `hand_easy` أو `hand_hard`. الأرقام بتتحسب لكل مجموعة لوحدها.
- `unclear` فيها السطور اللي فعلاً مش مقروءة. منها بيتحسب استرجاع unclear والزيادة.

## المجموعة الحالية: ١٠٠ صفحة اصطناعية

`eval/images/rx_0001.jpg` … `rx_0100.jpg` و`eval/labels/rx_0001.json` …
`rx_0100.json`، محوّلة من مجموعة Roshtaty الاصطناعية بـ
`python eval/convert_dataset.py --dataset <مجلد Roshtaty_Dataset>`. التحويل
مكتوب في السكربت نفسه، وملخصه:

| الحقل | من فين |
| --- | --- |
| الصورة | نفس `prepare_image` بتاع التطبيق: أطول ضلع ١٦٠٠، JPEG جودة ٨٥، من غير EXIF |
| `medicines[]` | `medication_names` في الـ annotation: `name`, `strength`, `form` |
| `dose` / `frequency` / `duration` | **فاضية**: المجموعة مش بتحددهم لكل دواء (فيها سطر تعليمات واحد للصفحة) |
| `notes` | سطر التعليمات العربي |
| `unclear` | `["[UNCLEAR]"]` لو الصفحة فيها سطر دواء متعمّد إنه يبقى مش مقروء |
| `group` | `hand_hard` لو الصفحة فيها أي `[UNCLEAR]` (٢٣ صفحة)، وإلا `hand_easy` (٧٧) |

مفيش `printed` في المجموعة دي: كل الصفحات مرسومة بخطوط handwriting.

### `[UNCLEAR]` معناها إيه في الحساب

السطر اللي الـ generator عمله مش مقروء عن قصد مالوش نص صح، فمفيش حاجة
يتقارن بيها. بدل كده `[UNCLEAR]` بتتحسب **صح** لو النظام حط أي حاجة في
صندوق `unclear` للصفحة دي، وتتحسب **غلط** لو طلع جدول من غير أي unclear.
ده بيقيس «قال إنه مش قادر يقرا» بدل «اخترع سطر»، مش دقة نص.

### الخانات اللي مش مقيسة

`score.py` بيقيس الخانات اللي المجموعة فيها إجابة فعلية بس، وبيكتب في
`eval/report.md` إيه اللي اتساب. في المجموعة دي: `dose` و`frequency`
و`duration` مش مقيسة، لأن مفيش إجابة مرجعية ليهم.

### حدود المجموعة (اقراها قبل أي رقم)

- ٥٠ وصفة بس ب١٠٠ رسمة: كل وصفة اتكررت في أكتر من ستايل، فالحالات
  المستقلة ٥٠ مش ١٠٠.
- مرسومة بخطوط + تشويه هندسي، مش مكتوبة بإيد. بتقيس المسار والـ pipeline،
  ومش بديل عن مجموعة خط حقيقي.
- الأرقام اللي من `--mode mock` بتقيس التوصيلات مش جودة القراءة (الـ mock
  بيرجع نفس القراءة لكل صورة).

## التشغيل

```bash
# 1) شغّل الـ ١٠٠ صفحة على المسار كله (mock من غير مفتاح، أو live بمفاتيحك)
python eval/run_eval.py --mode mock
python eval/run_eval.py --mode live

# 2) احسب
python eval/score.py --labels eval/labels --images eval/images --results eval/results
```

`eval/results/<name>.json` فيه رد `/api/v1/read` زي ما هو مع `http_status`
و`elapsed_ms`. لو حابب تقيس صورة واحدة بس: `--images` على مجلد فيه صورة.

المجموعة مقفولة: ممنوع تدخل في مكتبة الأمثلة، وممنوع تتعدل بعد أول قياس.
أي إضافة تبقى مجموعة تانية باسم version.
