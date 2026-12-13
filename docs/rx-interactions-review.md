# مراجعة أزواج التداخل — rx_pairs_avoid / rx_pairs_caution

ملف مولَّد من القاعدة بـ`python3 scripts/review_interactions.py`. مافيش أي حاجة
من الصفوف دي معروضة للمستخدم في التطبيق، والكود مابيعرضش تحذير تداخل خالص.
الملف ده قائمة المراجعة البشرية قبل أي عرض.

## الأرقام

- إجمالي الصفوف في القاعدتين: 238
- avoid: 13 (كلها مستبعدة)
- caution: 225
- مستبعد آليًا: 64
- محتاج مراجعة بشرية: 174 صف (بعد شيل الاقتباسات المكررة حرفيًا)
- أزواج فريدة في قايمة المراجعة: 142

## فلتر آلي (مش تشخيص)

الصف بيفضل للمراجعة لو الاقتباس بيذكر الدوا التاني بالاسم **و** مش صياغة
نفي زي «has not been studied» أو «no formal studies». الصفوف المستبعدة
مدرجة تحت بسبابها، والفلتر ده تقريبي: المراجع يقدر يرجّع أي صف.

## الصفوف المحتاجة مراجعة

### 1. Albendazole + Dexamethasone (caution)

- الاقتباس: 7 DRUG INTERACTIONS Dexamethasone: Steady-state trough concentrations of albendazole sulfoxide were about 56% higher when dexamethasone was coadministered with each dose of albendazole.
- القسم في النشرة: drug_interactions
- label_set: 06b5eefc-0b95-4862-b9b6-770063f2adf0 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2206b5eefc-0b95-4862-b9b6-770063f2adf0%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 2. Allopurinol + Amoxicillin (caution)

- الاقتباس: 7 DRUG INTERACTIONS The following drugs may increase the risk of serious skin reactions: bendamustine, thiazide diuretics, ampicillin and amoxicillin.
- القسم في النشرة: drug_interactions
- label_set: 005048dd-844f-468c-bf56-1a09727e3477 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22005048dd-844f-468c-bf56-1a09727e3477%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 3. Allopurinol + Warfarin (caution)

- الاقتباس: Warfarin Clinical Impact Allopurinol may inhibit the metabolism of warfarin, possibly enhancing its anticoagulant effect.
- القسم في النشرة: drug_interactions
- label_set: 005048dd-844f-468c-bf56-1a09727e3477 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22005048dd-844f-468c-bf56-1a09727e3477%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 4. Alprazolam + Carbamazepine (caution)

- الاقتباس: Examples Carbamazepine, phenytoin Ritonavir Clinical implication Interactions involving ritonavir and alprazolam are complex and time dependent.
- القسم في النشرة: drug_interactions
- label_set: 02840ea6-e4a0-96a0-e063-6394a90a19ae — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202840ea6-e4a0-96a0-e063-6394a90a19ae%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 5. Alprazolam + Clarithromycin (caution)

- الاقتباس: Examples Ketoconazole, itraconazole, clarithromycin Moderate or Weak Inhibitors of CYP3A Clinical implication Concomitant use of alprazolam with CYP3A inhibitors may increase the concentrations of alprazolam, resulting in increased risk of adverse reactions of alprazolam [see Clinical Pharmacology (12.3) ].
- القسم في النشرة: drug_interactions
- label_set: 02840ea6-e4a0-96a0-e063-6394a90a19ae — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202840ea6-e4a0-96a0-e063-6394a90a19ae%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 6. Alprazolam + Tramadol (caution)

- الاقتباس: Examples Morphine, buprenorphine, hydromorphone, oxymorphone, oxycodone, fentanyl, methadone, alfentanil, butorpenol, codeine, dihydrocodeine, meperidine, pentazocine, remifentanil, sufentanil, tapentadol, tramadol.
- القسم في النشرة: drug_interactions
- label_set: 02840ea6-e4a0-96a0-e063-6394a90a19ae — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202840ea6-e4a0-96a0-e063-6394a90a19ae%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 7. Amoxicillin + Allopurinol (caution)

- الاقتباس: (7.2) Co-administration with allopurinol increases the risk of rash.
- القسم في النشرة: drug_interactions
- label_set: 00fbd46e-05fd-4f8a-9f59-a7a4d01c8e54 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200fbd46e-05fd-4f8a-9f59-a7a4d01c8e54%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 8. Amoxicillin+Clavulanic Acid + Allopurinol (caution)

- الاقتباس: ( 7.2 ) Coadministration with allopurinol increases the risk of rash.
- القسم في النشرة: drug_interactions
- label_set: 00b86913-50c8-443f-8467-f4f499d358af — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200b86913-50c8-443f-8467-f4f499d358af%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 9. Azithromycin + Warfarin (caution)

- الاقتباس: () • Warfarin: Use with azithromycin may increase coagulation times;
- القسم في النشرة: drug_interactions
- label_set: 003307c5-3f73-4a5d-a704-bfdea3c656e8 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22003307c5-3f73-4a5d-a704-bfdea3c656e8%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 10. Carbamazepine + Albendazole (caution)

- الاقتباس: carbamazepine causes, or would be expected to cause, decreased levels of the following drugs, for which monitoring of concentrations or dosage adjustment may be necessary: acetaminophen, albendazole, alprazolam, aprepitant, buprenorphone, bupropion, citalopram, clonazepam, clozapine, corticosteroids (e.g., prednisolone, dexamethasone), cyclosporine, dicumarol, dihydropyridine calcium
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 11. Carbamazepine + Alprazolam (caution)

- الاقتباس: causes, or would be expected to cause, decreased levels of the following drugs, for which monitoring of concentrations or dosage adjustment may be necessary: acetaminophen, albendazole, alprazolam, aprepitant, buprenorphone, bupropion, citalopram, clonazepam, clozapine, corticosteroids (e.g., prednisolone, dexamethasone), cyclosporine, dicumarol, dihydropyridine calcium channel
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 12. Carbamazepine + Ciprofloxacin (caution)

- الاقتباس: Drugs that have been shown, or would be expected, to increase plasma carbamazepine levels include aprepitant, cimetidine, ciprofloxacin, danazol, diltiazem, macrolides (e.g., erythromycin, clarithromycin), fluoxetine, fluvoxamine, trazodone, omeprazole, oxybutynin, isoniazid, niacinamide (nicotinamide), azoles (e.g.,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 13. Carbamazepine + Clarithromycin (caution)

- الاقتباس: Drugs that have been shown, or would be expected, to increase plasma carbamazepine levels include aprepitant, cimetidine, ciprofloxacin, danazol, diltiazem, macrolides (e.g., erythromycin, clarithromycin), fluoxetine, fluvoxamine, trazodone, omeprazole, oxybutynin, isoniazid, niacinamide (nicotinamide), azoles (e.g., ketaconazole, itraconazole, fluconazole, voriconazole), acetazolamide,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 14. Carbamazepine + Dexamethasone (caution)

- الاقتباس: or dosage adjustment may be necessary: acetaminophen, albendazole, alprazolam, aprepitant, buprenorphone, bupropion, citalopram, clonazepam, clozapine, corticosteroids (e.g., prednisolone, dexamethasone), cyclosporine, dicumarol, dihydropyridine calcium channel blockers (e.g., felodipine), doxycycline, ethosuximide, everolimus, haloperidol, imatinib, itraconazole, lamotrigine,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 15. Carbamazepine + Doxycycline (caution)

- الاقتباس: bupropion, citalopram, clonazepam, clozapine, corticosteroids (e.g., prednisolone, dexamethasone), cyclosporine, dicumarol, dihydropyridine calcium channel blockers (e.g., felodipine), doxycycline, ethosuximide, everolimus, haloperidol, imatinib, itraconazole, lamotrigine, levothyroxine, methadone, methsuximide, mianserin, midazolam, olanzapine, oral and other hormonal
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 16. Carbamazepine + Fluconazole (caution)

- الاقتباس: (e.g., erythromycin, clarithromycin), fluoxetine, fluvoxamine, trazodone, omeprazole, oxybutynin, isoniazid, niacinamide (nicotinamide), azoles (e.g., ketaconazole, itraconazole, fluconazole, voriconazole), acetazolamide, verapamil, ticlopidine, grapefruit juice, and protease inhibitors.
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 17. Carbamazepine + Fluoxetine (caution)

- الاقتباس: shown, or would be expected, to increase plasma carbamazepine levels include aprepitant, cimetidine, ciprofloxacin, danazol, diltiazem, macrolides (e.g., erythromycin, clarithromycin), fluoxetine, fluvoxamine, trazodone, omeprazole, oxybutynin, isoniazid, niacinamide (nicotinamide), azoles (e.g., ketaconazole, itraconazole, fluconazole, voriconazole), acetazolamide, verapamil,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 18. Carbamazepine + Ibuprofen (caution)

- الاقتباس: Concomitant use of carbamazepine with olanzapine, dantrolene, or ibuprofen may increase plasma carbamazepine levels.
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 19. Carbamazepine + Levothyroxine (caution)

- الاقتباس: cyclosporine, dicumarol, dihydropyridine calcium channel blockers (e.g., felodipine), doxycycline, ethosuximide, everolimus, haloperidol, imatinib, itraconazole, lamotrigine, levothyroxine, methadone, methsuximide, mianserin, midazolam, olanzapine, oral and other hormonal contraceptives, oxcarbazepine, paliperidone, phensuximide, phenytoin, praziquantel, protease inhibitors,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 20. Carbamazepine + Omeprazole (caution)

- الاقتباس: increase plasma carbamazepine levels include aprepitant, cimetidine, ciprofloxacin, danazol, diltiazem, macrolides (e.g., erythromycin, clarithromycin), fluoxetine, fluvoxamine, trazodone, omeprazole, oxybutynin, isoniazid, niacinamide (nicotinamide), azoles (e.g., ketaconazole, itraconazole, fluconazole, voriconazole), acetazolamide, verapamil, ticlopidine, grapefruit juice, and
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 21. Carbamazepine + Paracetamol(Acetaminophen) (caution)

- الاقتباس: In addition, carbamazepine causes, or would be expected to cause, decreased levels of the following drugs, for which monitoring of concentrations or dosage adjustment may be necessary: acetaminophen, albendazole, alprazolam, aprepitant, buprenorphone, bupropion, citalopram, clonazepam, clozapine, corticosteroids (e.g., prednisolone, dexamethasone), cyclosporine, dicumarol,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 22. Carbamazepine + Prednisolone (caution)

- الاقتباس: or dosage adjustment may be necessary: acetaminophen, albendazole, alprazolam, aprepitant, buprenorphone, bupropion, citalopram, clonazepam, clozapine, corticosteroids (e.g., prednisolone, dexamethasone), cyclosporine, dicumarol, dihydropyridine calcium channel blockers (e.g., felodipine), doxycycline, ethosuximide, everolimus, haloperidol, imatinib, itraconazole,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 23. Carbamazepine + Rivaroxaban (caution)

- الاقتباس: Concomitant use of carbamazepine with rivaroxaban, apixaban, dabigatran, and edoxaban (direct acting oral anticoagulants) is expected to result in decreased plasma concentration of these anticoagulants that may be insufficient to achieve the intended therapeutic effect.
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 24. Carbamazepine + Sertraline (caution)

- الاقتباس: mianserin, midazolam, olanzapine, oral and other hormonal contraceptives, oxcarbazepine, paliperidone, phensuximide, phenytoin, praziquantel, protease inhibitors, risperidone, sertraline, sirolimus, tadalafil, theophylline, tiagabine, topiramate, tramadol, trazodone, tricyclic antidepressants (e.g., imipramine, amitriptyline, nortriptyline), valproate, warfarin,
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 25. Carbamazepine + Tramadol (caution)

- الاقتباس: contraceptives, oxcarbazepine, paliperidone, phensuximide, phenytoin, praziquantel, protease inhibitors, risperidone, sertraline, sirolimus, tadalafil, theophylline, tiagabine, topiramate, tramadol, trazodone, tricyclic antidepressants (e.g., imipramine, amitriptyline, nortriptyline), valproate, warfarin, ziprasidone, zonisamide.
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 26. Carbamazepine + Warfarin (caution)

- الاقتباس: sertraline, sirolimus, tadalafil, theophylline, tiagabine, topiramate, tramadol, trazodone, tricyclic antidepressants (e.g., imipramine, amitriptyline, nortriptyline), valproate, warfarin, ziprasidone, zonisamide.
- القسم في النشرة: drug_interactions
- label_set: 047bc284-060a-4db9-bf37-75d10f95a0a6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22047bc284-060a-4db9-bf37-75d10f95a0a6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 27. Carbimazole + Warfarin (caution)

- الاقتباس: Drug Interactions Anticoagulants (oral) Due to potential inhibition of vitamin K activity by methimazole, the activity of oral anticoagulants (e.g., warfarin) may be increased;
- القسم في النشرة: drug_interactions
- label_set: 05a8fed7-f805-4c59-8840-630174b6d130 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205a8fed7-f805-4c59-8840-630174b6d130%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 28. Carvedilol + Fluconazole (caution)

- الاقتباس: The concomitant administration of amiodarone or other CYP2C9 inhibitors such as fluconazole with carvedilol may enhance the β-blocking activity, resulting in further slowing of the heart rate or cardiac conduction.
- القسم في النشرة: drug_interactions
- label_set: 010290af-81f4-0037-e063-6394a90a4638 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22010290af-81f4-0037-e063-6394a90a4638%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 29. Cefixime + Carbamazepine (caution)

- الاقتباس: 7 DRUG INTERACTIONS Elevated carbamazepine levels have been reported in postmarketing experience when cefixime is administered concomitantly.
- القسم في النشرة: drug_interactions
- label_set: 3194433c-c04e-442b-9668-fbeb0a15bac7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%223194433c-c04e-442b-9668-fbeb0a15bac7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 30. Cefixime + Warfarin (caution)

- الاقتباس: ( 7.1 ) Increased prothrombin time, with or without clinical bleeding, has been reported when cefixime is administered concomitantly with warfarin and anticoagulants.
- القسم في النشرة: drug_interactions
- label_set: 3194433c-c04e-442b-9668-fbeb0a15bac7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%223194433c-c04e-442b-9668-fbeb0a15bac7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 31. Ceftriaxone + Fluconazole (caution)

- الاقتباس: 7 DRUG INTERACTIONS Vancomycin, amsacrine, aminoglycosides, and fluconazole are physically incompatible.
- القسم في النشرة: drug_interactions
- label_set: 67153914-16bc-490d-82d7-638061618467 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2267153914-16bc-490d-82d7-638061618467%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 32. Ciprofloxacin + Warfarin (caution)

- الاقتباس: However, the systemic administration of some quinolones has been shown to elevate plasma concentrations of theophylline, interfere with the metabolism of caffeine, enhance the effects of the oral anticoagulant, warfarin, and its derivatives, and has been associated with transient elevations in serum creatinine in patients receiving cyclosporine concomitantly.
- القسم في النشرة: drug_interactions
- label_set: 05b2836d-cd3d-4d7f-970c-66ec2d788667 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205b2836d-cd3d-4d7f-970c-66ec2d788667%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 33. Clarithromycin + Alprazolam (caution)

- الاقتباس: Alprazolam Triazolam Triazolam, Alprazolam: Caution and appropriate dose adjustments should be considered when triazolam or alprazolam is co-administered with clarithromycin.
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 34. Clarithromycin + Amlodipine (caution)

- الاقتباس: Amlodipine Diltiazem Amlodipine, Diltiazem: [See Warnings and Precautions ( 5.4 )] Nifedipine Nifedipine: Nifedipine is a substrate for CYP3A.
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 35. Clarithromycin + Atorvastatin (caution)

- الاقتباس: exposure of these drugs by inhibition of CYP3A metabolism, thereby increasing the risk of toxicities from these drugs [see Contraindications ( 4.5 ) and Warnings and Precautions ( 5.4 )] Atorvastatin, Pravastatin, Fluvastatin: [See Warnings and Precautions ( 5.4 )] Atorvastatin Pravastatin Use With Caution Fluvastatin No Dose Adjustment Hypoglycemic Agents: Nateglinide Pioglitazone
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 36. Clarithromycin + Carbamazepine (caution)

- الاقتباس: Clarithromycin tablets should be used with caution in patients receiving treatment with other drugs known to be CYP3A enzyme substrates, especially if the CYP3A substrate has a narrow safety margin (e.g., carbamazepine) and/or the substrate is extensively metabolized by this enzyme.
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 37. Clarithromycin + Fluconazole (caution)

- الاقتباس: Fluconazole No Dose Adjustment Fluconazole: [see Pharmacokinetics ( 12.3 )] Anti-Gout Agents: Colchicine (in patients with renal or hepatic impairment) Contraindicated Colchicine: Colchicine is a substrate for both CYP3A and the efflux transporter, P-glycoprotein (Pgp).
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 38. Clarithromycin + Methylprednisolone (caution)

- الاقتباس: Other Drugs Metabolized by CYP3A: Alfentanil Bromocriptine Cilostazol Methylprednisolone Vinblastine Phenobarbital St.
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 39. Clarithromycin + Sildenafil (caution)

- الاقتباس: Phosphodiesterase inhibitors: Sildenafil Tadalafil Vardenafil Use With Caution Sildenafil, Tadalafil, Vardenafil: Each of these phosphodiesterase inhibitors is primarily metabolized by CYP3A, and CYP3A will be inhibited by concomitant administration of clarithromycin.
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 40. Clarithromycin + Warfarin (caution)

- الاقتباس: Oral Anticoagulants: Warfarin Use With Caution Oral anticoagulants: Spontaneous reports in the postmarketing period suggest that concomitant administration of clarithromycin and oral anticoagulants may potentiate the effects of the oral anticoagulants.
- القسم في النشرة: drug_interactions
- label_set: 0be243c6-de02-45dd-8210-cab1bbc8dfa7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220be243c6-de02-45dd-8210-cab1bbc8dfa7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 41. Clopidogrel + Esomeprazole (caution)

- الاقتباس: Omeprazole or Esomeprazole Avoid concomitant use of clopidogrel with omeprazole or esomeprazole.
- القسم في النشرة: drug_interactions
- label_set: 02f0eaf8-0fc2-425d-8259-cef00156e25d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202f0eaf8-0fc2-425d-8259-cef00156e25d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 42. Clopidogrel + Lansoprazole (caution)

- الاقتباس: Dexlansoprazole, lansoprazole, and pantoprazole had less effect on the antiplatelet activity of clopidogrel than did omeprazole or esomeprazole [ see Warnings and Precautions ( 5.1 ) and Clinical Pharmacology ( 12.3 ) ].
- القسم في النشرة: drug_interactions
- label_set: 02f0eaf8-0fc2-425d-8259-cef00156e25d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202f0eaf8-0fc2-425d-8259-cef00156e25d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 43. Clopidogrel + Omeprazole (caution)

- الاقتباس: Omeprazole or Esomeprazole Avoid concomitant use of clopidogrel with omeprazole or esomeprazole.
- القسم في النشرة: drug_interactions
- label_set: 02f0eaf8-0fc2-425d-8259-cef00156e25d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202f0eaf8-0fc2-425d-8259-cef00156e25d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 44. Clopidogrel + Pantoprazole (caution)

- الاقتباس: Dexlansoprazole, lansoprazole, and pantoprazole had less effect on the antiplatelet activity of clopidogrel than did omeprazole or esomeprazole [ see Warnings and Precautions ( 5.1 ) and Clinical Pharmacology ( 12.3 ) ].
- القسم في النشرة: drug_interactions
- label_set: 02f0eaf8-0fc2-425d-8259-cef00156e25d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202f0eaf8-0fc2-425d-8259-cef00156e25d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 45. Clopidogrel + Warfarin (caution)

- الاقتباس: ( 7.3 ) • Nonsteroidal anti-inflammatory drugs (NSAIDs), warfarin, selective serotonin and serotonin norepinephrine reuptake inhibitors (SSRIs, SNRIs): Increases risk of bleeding.
- القسم في النشرة: drug_interactions
- label_set: 02f0eaf8-0fc2-425d-8259-cef00156e25d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202f0eaf8-0fc2-425d-8259-cef00156e25d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 46. Colchicine + Atorvastatin (caution)

- الاقتباس: Other Potentially Significant Drug Interactions Concomitant Drug Class or Food Noted or Anticipated Outcome Clinical Comment HMG-CoA Reductase Inhibitors: atorvastatin, fluvastatin, lovastatin, pravastatin, simvastatin Pharmacokinetic and/or pharmacodynamic interaction: the addition of one drug to a stable long-term regimen of the other has resulted in
- القسم في النشرة: drug_interactions
- label_set: 0f69b9c6-8c00-45e2-b950-34dc5ae62352 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220f69b9c6-8c00-45e2-b950-34dc5ae62352%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 47. Colchicine + Azithromycin (caution)

- الاقتباس: 240 mg daily, 5 days 0.6 mg single dose 24 40.1 (-47.1 to 149.5) 103.3 (-9.8 to 217.2) Diltiazem 240 mg daily, 7 days 0.6 mg single dose 20 44.2 (-46.0 to 318.3) 93.4 (-30.2 to 338.6) Azithromycin 500 mg x 1 day, then 250 mg x 4 days 0.6 mg single dose 21 21.6 (-41.7 to 222.0) 57.1 (-24.3 to 241.1) Grapefruit juice 240 mL twice daily, 4 days 0.6 mg single dose 21 -2.55 (-53.4 to
- القسم في النشرة: drug_interactions
- label_set: 0f69b9c6-8c00-45e2-b950-34dc5ae62352 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220f69b9c6-8c00-45e2-b950-34dc5ae62352%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 48. Colchicine + Simvastatin (caution)

- الاقتباس: Significant Drug Interactions Concomitant Drug Class or Food Noted or Anticipated Outcome Clinical Comment HMG-CoA Reductase Inhibitors: atorvastatin, fluvastatin, lovastatin, pravastatin, simvastatin Pharmacokinetic and/or pharmacodynamic interaction: the addition of one drug to a stable long-term regimen of the other has resulted in myopathy and rhabdomyolysis (including a fatality)
- القسم في النشرة: drug_interactions
- label_set: 0f69b9c6-8c00-45e2-b950-34dc5ae62352 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220f69b9c6-8c00-45e2-b950-34dc5ae62352%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 49. Dexamethasone + Carbamazepine (caution)

- الاقتباس: Hepatic Enzyme Inducers, Inhibitors and Substrates: Drugs which induce cytochrome P450 3A4 (CYP 3A4) enzyme activity (e.g., barbiturates, phenytoin, carbamazepine, rifampin) may enhance the metabolism of corticosteroids and require that the dosage of the corticosteroid be increased.
- القسم في النشرة: drug_interactions
- label_set: 01cfaa3e-5e30-18fa-e063-6394a90a084e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201cfaa3e-5e30-18fa-e063-6394a90a084e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 50. Dexamethasone + Warfarin (caution)

- الاقتباس: Anticoagulants, Oral: Co-administration of corticosteroids and warfarin usually results in inhibition of response to warfarin, although there have been some conflicting reports.
- القسم في النشرة: drug_interactions
- label_set: 01cfaa3e-5e30-18fa-e063-6394a90a084e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201cfaa3e-5e30-18fa-e063-6394a90a084e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 51. Diazepam + Fluoxetine (caution)

- الاقتباس: At present, this reaction is known to occur with cimetidine, ketoconazole, fluvoxamine, fluoxetine, and omeprazole.
- القسم في النشرة: drug_interactions
- label_set: 01f04ee4-fff9-499a-8213-984e16368084 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201f04ee4-fff9-499a-8213-984e16368084%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 52. Diazepam + Omeprazole (caution)

- الاقتباس: At present, this reaction is known to occur with cimetidine, ketoconazole, fluvoxamine, fluoxetine, and omeprazole.
- القسم في النشرة: drug_interactions
- label_set: 01f04ee4-fff9-499a-8213-984e16368084 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201f04ee4-fff9-499a-8213-984e16368084%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 53. Diclofenac Potassium + Furosemide (caution)

- الاقتباس: Diuretics Clinical Impact: Clinical studies, as well as postmarketing observations, showed that NSAIDs reduced the natriuretic effect of loop diuretics (e.g., furosemide) and thiazide diuretics in some patients.
- القسم في النشرة: drug_interactions
- label_set: 0d83cab3-c698-4763-9e77-27d72ba94e30 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220d83cab3-c698-4763-9e77-27d72ba94e30%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 54. Diclofenac Potassium + Warfarin (caution)

- الاقتباس: Clinically Significant Drug Interactions with Diclofenac Drugs That Interfere with Hemostasis Clinical Impact: •Diclofenac and anticoagulants such as warfarin have a synergistic effect on bleeding.
- القسم في النشرة: drug_interactions
- label_set: 0d83cab3-c698-4763-9e77-27d72ba94e30 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220d83cab3-c698-4763-9e77-27d72ba94e30%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 55. Diclofenac Sodium + Furosemide (caution)

- الاقتباس: Diuretics Clinical Impact: Clinical studies, as well as post-marketing observations, showed that NSAIDs reduced the natriuretic effect of loop diuretics (e.g., furosemide) and thiazide diuretics in some patients.
- القسم في النشرة: drug_interactions
- label_set: 02e90e33-384f-4e29-b508-2503def22214 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202e90e33-384f-4e29-b508-2503def22214%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 56. Diclofenac Sodium + Warfarin (caution)

- الاقتباس: Table 3: Clinically Significant Drug Interactions with Diclofenac Drugs That Interfere with Hemostasis Clinical Impact: Diclofenac and anticoagulants such as warfarin have a synergistic effect on bleeding.
- القسم في النشرة: drug_interactions
- label_set: 02e90e33-384f-4e29-b508-2503def22214 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202e90e33-384f-4e29-b508-2503def22214%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 57. Digoxine + Alprazolam (caution)

- الاقتباس: Saquinavir 27% 49% Spironolactone 25% NA Telmisartan 20 to 49% NA Tricagrelor 31% 28% Tolvaptan 30% 20% Trimethoprim 22 to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin, cyclosporine, diclofenac, diphenoxylate, epoprostenol, esomeprazole, ibuprofen, ketoconazole, lansoprazole, metformin, omeprazole Measure serum digoxin concentrations before
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 58. Digoxine + Atorvastatin (caution)

- الاقتباس: 180% Propafenone NA 60-270% Quinidine 100% NA Ranolazine 50% NA Ritonavir NA 86% Telaprevir 50% 85% Tetracycline 100% NA Verapamil 50-75% NA Digoxin concentrations increased less than 50% Atorvastatin 22% 15% Carvedilol 16% 14% Measure serum digoxin concentrations before initiating concomitant drugs.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 59. Digoxine + Azithromycin (caution)

- الاقتباس: 49% Spironolactone 25% NA Telmisartan 20 to 49% NA Tricagrelor 31% 28% Tolvaptan 30% 20% Trimethoprim 22 to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin, cyclosporine, diclofenac, diphenoxylate, epoprostenol, esomeprazole, ibuprofen, ketoconazole, lansoprazole, metformin, omeprazole Measure serum digoxin concentrations before initiating
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 60. Digoxine + Carvedilol (caution)

- الاقتباس: 60-270% Quinidine 100% NA Ranolazine 50% NA Ritonavir NA 86% Telaprevir 50% 85% Tetracycline 100% NA Verapamil 50-75% NA Digoxin concentrations increased less than 50% Atorvastatin 22% 15% Carvedilol 16% 14% Measure serum digoxin concentrations before initiating concomitant drugs.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 61. Digoxine + Clarithromycin (caution)

- الاقتباس: Captopril 58% 39% Clarithromycin NA 70% Dronedarone NA 150% Gentamicin 129-212% NA Erythromycin 100% NA Itraconazole 80% NA Lapatinib NA 180% Propafenone NA 60-270% Quinidine 100% NA Ranolazine 50% NA Ritonavir NA 86%
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 62. Digoxine + Esomeprazole (caution)

- الاقتباس: 28% Tolvaptan 30% 20% Trimethoprim 22 to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin, cyclosporine, diclofenac, diphenoxylate, epoprostenol, esomeprazole, ibuprofen, ketoconazole, lansoprazole, metformin, omeprazole Measure serum digoxin concentrations before initiating concomitant drugs.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 63. Digoxine + Ibuprofen (caution)

- الاقتباس: 30% 20% Trimethoprim 22 to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin, cyclosporine, diclofenac, diphenoxylate, epoprostenol, esomeprazole, ibuprofen, ketoconazole, lansoprazole, metformin, omeprazole Measure serum digoxin concentrations before initiating concomitant drugs.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 64. Digoxine + Lansoprazole (caution)

- الاقتباس: to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin, cyclosporine, diclofenac, diphenoxylate, epoprostenol, esomeprazole, ibuprofen, ketoconazole, lansoprazole, metformin, omeprazole Measure serum digoxin concentrations before initiating concomitant drugs.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 65. Digoxine + Metoclopramide (caution)

- الاقتباس: Digoxin concentrations decreased Acarbose, activated charcoal, albuterol, antacids, certain cancer chemotherapy or radiation therapy, cholestyramine, colestipol, extenatide, kaolin-pectin, meals high in bran, metoclopramide, miglitol, neomycin, penicillamine, phenytoin, rifampin, St.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 66. Digoxine + Omeprazole (caution)

- الاقتباس: Tolvaptan 30% 20% Trimethoprim 22 to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin, cyclosporine, diclofenac, diphenoxylate, epoprostenol, esomeprazole, ibuprofen, ketoconazole, lansoprazole, metformin, omeprazole Measure serum digoxin concentrations before initiating concomitant drugs.
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 67. Digoxine + Spironolactone (caution)

- الاقتباس: Conivaptan 33% 43% Diltiazem 20% NA Indomethacin 40% NA Mirabegron 29% 27% Nefazodone 27% 15% Nifedipine 45% NA Propantheline 24% 24% Quinine NA 33% Rabeprazole 29% 19% Saquinavir 27% 49% Spironolactone 25% NA Telmisartan 20 to 49% NA Tricagrelor 31% 28% Tolvaptan 30% 20% Trimethoprim 22 to 28% NA Digoxin concentrations increased, but magnitude is unclear Alprazolam, azithromycin,
- القسم في النشرة: drug_interactions
- label_set: 03612934-62f4-4002-85af-6c66cd172acb — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203612934-62f4-4002-85af-6c66cd172acb%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 68. Doxycycline + Carbamazepine (caution)

- الاقتباس: Barbiturates, carbamazepine, and phenytoin decrease the half-life of doxycycline.
- القسم في النشرة: drug_interactions
- label_set: 00b2aa98-dea2-90c3-e063-6294a90a35d6 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200b2aa98-dea2-90c3-e063-6294a90a35d6%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 69. Enalapril + Spironolactone (caution)

- الاقتباس: Potassium-sparing diuretics (e.g., spironolactone, triamterene, or amiloride), potassium supplements, or potassium-containing salt substitutes may lead to significant increases in serum potassium.
- القسم في النشرة: drug_interactions
- label_set: 074fe718-88d8-365c-e063-6394a90a299d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22074fe718-88d8-365c-e063-6394a90a299d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 70. Escitalopram + Carbamazepine (caution)

- الاقتباس: Carbamazepine Clinical Impact: Combined administration of racemic citalopram (40 mg/day for 14 days) and carbamazepine (titrated to 400 mg/day for 35 days) did not significantly affect the pharmacokinetics of carbamazepine, a CYP3A4 substrate.
- القسم في النشرة: drug_interactions
- label_set: 09945404-e4cf-6269-e063-6294a90a5b8d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2209945404-e4cf-6269-e063-6294a90a5b8d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 71. Escitalopram + Warfarin (caution)

- الاقتباس: Drugs That Interfere With Hemostasis (NSAIDs, Aspirin, Warfarin, etc.) Clinical Impact: Concomitant use of escitalopram oxalate and an antiplatelet or anticoagulant may potentiate the risk of bleeding.
- القسم في النشرة: drug_interactions
- label_set: 09945404-e4cf-6269-e063-6294a90a5b8d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2209945404-e4cf-6269-e063-6294a90a5b8d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 72. Famotidine + Tizanidine (caution)

- الاقتباس: ( 7.1 ) • Tizanidine (CYP1A2) Substrate: Potential for substantial increases in blood concentrations of tizanidine resulting in hypotension, bradycardia or excessive drowsiness;
- القسم في النشرة: drug_interactions
- label_set: 002875d2-8c30-2d2e-e063-6294a90ae01e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22002875d2-8c30-2d2e-e063-6294a90ae01e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 73. Fluconazole + Amlodipine (caution)

- الاقتباس: Calcium channel blockers : Certain calcium channel antagonists (nifedipine, isradipine, amlodipine, verapamil, and felodipine) are metabolized by CYP3A4.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 74. Fluconazole + Atorvastatin (caution)

- الاقتباس: HMG-CoA reductase inhibitors : The risk of myopathy and rhabdomyolysis increases when fluconazole is coadministered with HMG-CoA reductase inhibitors metabolized through CYP3A4, such as atorvastatin and simvastatin, or through CYP2C9, such as fluvastatin.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 75. Fluconazole + Azithromycin (caution)

- الاقتباس: ) Azithromycin: An open-label, randomized, three-way crossover study in 18 healthy subjects assessed the effect of a single 800 mg oral dose of fluconazole on the pharmacokinetics of a single 1200 mg oral dose of azithromycin as well as the effects of azithromycin on the pharmacokinetics of fluconazole.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 76. Fluconazole + Carbamazepine (caution)

- الاقتباس: Carbamazepine : Fluconazole inhibits the metabolism of carbamazepine and an increase in serum carbamazepine of 30% has been observed.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 77. Fluconazole + Hydrochlorothiazide (caution)

- الاقتباس: Hydrochlorothiazide: Concomitant oral administration of 100 mg fluconazole and 50 mg hydrochlorothiazide for 10 days in 13 normal volunteers resulted in a significant increase in fluconazole AUC and C max compared to fluconazole given alone.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 78. Fluconazole + Ibuprofen (caution)

- الاقتباس: Similarly, the C max and AUC of the pharmacologically active isomer [S-(+)-ibuprofen] were increased by 15% and 82%, respectively, when fluconazole was coadministered with racemic ibuprofen (400 mg) compared to administration of racemic ibuprofen alone.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 79. Fluconazole + Naproxen (caution)

- الاقتباس: Although not specifically studied, fluconazole has the potential to increase the systemic exposure of other non-steroidal anti-inflammatory drugs (NSAIDs) that are metabolized by CYP2C9 (e.g., naproxen, lornoxicam, meloxicam, diclofenac).
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 80. Fluconazole + Simvastatin (caution)

- الاقتباس: HMG-CoA reductase inhibitors : The risk of myopathy and rhabdomyolysis increases when fluconazole is coadministered with HMG-CoA reductase inhibitors metabolized through CYP3A4, such as atorvastatin and simvastatin, or through CYP2C9, such as fluvastatin.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 81. Fluconazole + Warfarin (caution)

- الاقتباس: (See PRECAUTIONS .) Warfarin: There was a significant increase in prothrombin time response (area under the prothrombin time-time curve) following a single dose of warfarin (15 mg) administered to 13 normal male volunteers following oral fluconazole 200 mg administered daily for 14 days as compared to the administration of warfarin alone.
- القسم في النشرة: drug_interactions
- label_set: 01df20c4-7b94-044e-e063-6394a90a406a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201df20c4-7b94-044e-e063-6394a90a406a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 82. Fluoxetine + Alprazolam (caution)

- الاقتباس: discontinued ( 5.2 , 7.7 ) • CNS Acting Drugs: Caution should be used when taken in combination with other centrally acting drugs ( 7.2 ) • Benzodiazepines: Diazepam – increased t ½ , alprazolam - further psychomotor performance decrement due to increased levels ( 7.7 ) • Antipsychotics: Potential for elevation of haloperidol and clozapine levels ( 7.7 ) • Anticonvulsants:
- القسم في النشرة: drug_interactions
- label_set: 05b0781b-50e2-4311-bde0-430b96e2ef8e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205b0781b-50e2-4311-bde0-430b96e2ef8e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 83. Fluoxetine + Carbamazepine (caution)

- الاقتباس: decrement due to increased levels ( 7.7 ) • Antipsychotics: Potential for elevation of haloperidol and clozapine levels ( 7.7 ) • Anticonvulsants: Potential for elevated phenytoin and carbamazepine levels and clinical anticonvulsant toxicity ( 7.7 ) • Serotonergic Drugs: ( 2.9 , 2.10 , 4.1 , 5.2 ) • Drugs that Interfere with Hemostasis (e.g.
- القسم في النشرة: drug_interactions
- label_set: 05b0781b-50e2-4311-bde0-430b96e2ef8e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205b0781b-50e2-4311-bde0-430b96e2ef8e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 84. Fluoxetine + Diazepam (caution)

- الاقتباس: fluoxetine has been recently discontinued ( 5.2 , 7.7 ) • CNS Acting Drugs: Caution should be used when taken in combination with other centrally acting drugs ( 7.2 ) • Benzodiazepines: Diazepam – increased t ½ , alprazolam - further psychomotor performance decrement due to increased levels ( 7.7 ) • Antipsychotics: Potential for elevation of haloperidol and clozapine levels ( 7.7
- القسم في النشرة: drug_interactions
- label_set: 05b0781b-50e2-4311-bde0-430b96e2ef8e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205b0781b-50e2-4311-bde0-430b96e2ef8e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 85. Fluoxetine + Warfarin (caution)

- الاقتباس: NSAIDs, Aspirin, Warfarin): May potentiate the risk of bleeding ( 7.4 ) • Drugs Tightly Bound to Plasma Proteins: May cause a shift in plasma concentrations ( 7.6 , 7.7 ) • Olanzapine: When used in combination with
- القسم في النشرة: drug_interactions
- label_set: 05b0781b-50e2-4311-bde0-430b96e2ef8e — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205b0781b-50e2-4311-bde0-430b96e2ef8e%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 86. Fluticasone Propionate + Clarithromycin (caution)

- الاقتباس: The use of strong CYP3A4 inhibitors (e.g., ritonavir, atazanavir, clarithromycin, indinavir, itraconazole, nefazodone, nelfinavir, saquinavir, ketoconazole, telithromycin) with FLOVENT DISKUS is not recommended because increased systemic corticosteroid adverse effects may occur.
- القسم في النشرة: drug_interactions
- label_set: 038e6c40-9421-40ef-874b-8f4d7110a74a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22038e6c40-9421-40ef-874b-8f4d7110a74a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 87. Furosemide + Acetylsalicylic Acid (caution)

- الاقتباس: One study in six subjects demonstrated that the combination of furosemide and acetylsalicylic acid temporarily reduced creatinine clearance in patients with chronic renal insufficiency.
- القسم في النشرة: drug_interactions
- label_set: 01a5f094-b473-4e46-9e61-69d5ec6dd766 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201a5f094-b473-4e46-9e61-69d5ec6dd766%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 88. Gabapentin + Carbamazepine (caution)

- الاقتباس: Carbamazepine Steady-state trough plasma carbamazepine and carbamazepine 10, 11 epoxide concentrations were not affected by concomitant gabapentin (400 mg three times a day;
- القسم في النشرة: drug_interactions
- label_set: 01b810b7-f4c8-4412-bbc5-b9220d8770d8 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201b810b7-f4c8-4412-bbc5-b9220d8770d8%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 89. Gabapentin + Naproxen (caution)

- الاقتباس: Naproxen Coadministration (N=18) of naproxen sodium capsules (250 mg) with Gabapentin (125 mg) appears to increase the amount of gabapentin absorbed by 12% to 15%.
- القسم في النشرة: drug_interactions
- label_set: 01b810b7-f4c8-4412-bbc5-b9220d8770d8 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201b810b7-f4c8-4412-bbc5-b9220d8770d8%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 90. Glimepiride + Clarithromycin (caution)

- الاقتباس: fibrates, propoxyphene, pentoxifylline, somatostatin analogs, anabolic steroids and androgens, cyclophosphamide, phenyramidol, guanethidine, fluconazole, sulfinpyrazone, tetracyclines, clarithromycin, disopyramide, quinolones, and those drugs that are highly protein-bound, such as fluoxetine, nonsteroidal anti-inflammatory drugs, salicylates, sulfonamides, chloramphenicol, coumarins,
- القسم في النشرة: drug_interactions
- label_set: 0003458f-352a-46fa-9d99-230daa76ae29 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220003458f-352a-46fa-9d99-230daa76ae29%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 91. Glimepiride + Fluconazole (caution)

- الاقتباس: (ACE) inhibitors, H 2 receptor antagonists, fibrates, propoxyphene, pentoxifylline, somatostatin analogs, anabolic steroids and androgens, cyclophosphamide, phenyramidol, guanethidine, fluconazole, sulfinpyrazone, tetracyclines, clarithromycin, disopyramide, quinolones, and those drugs that are highly protein-bound, such as fluoxetine, nonsteroidal anti-inflammatory drugs,
- القسم في النشرة: drug_interactions
- label_set: 0003458f-352a-46fa-9d99-230daa76ae29 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220003458f-352a-46fa-9d99-230daa76ae29%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 92. Glimepiride + Fluoxetine (caution)

- الاقتباس: cyclophosphamide, phenyramidol, guanethidine, fluconazole, sulfinpyrazone, tetracyclines, clarithromycin, disopyramide, quinolones, and those drugs that are highly protein-bound, such as fluoxetine, nonsteroidal anti-inflammatory drugs, salicylates, sulfonamides, chloramphenicol, coumarins, probenecid and monoamine oxidase inhibitors.
- القسم في النشرة: drug_interactions
- label_set: 0003458f-352a-46fa-9d99-230daa76ae29 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220003458f-352a-46fa-9d99-230daa76ae29%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 93. Insulin Glargine + Fluoxetine (caution)

- الاقتباس: Interactions with BASAGLAR Drugs That May Increase the Risk of Hypoglycemia Drugs: Antidiabetic agents, ACE inhibitors, angiotensin II receptor blocking agents, disopyramide, fibrates, fluoxetine, monoamine oxidase inhibitors, pentoxifylline, pramlintide, salicylates, somatostatin analogs (e.g., octreotide), and sulfonamide antibiotics.
- القسم في النشرة: drug_interactions
- label_set: 0ad21db3-2b1c-4ed9-a687-bdd6a74d0aae — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220ad21db3-2b1c-4ed9-a687-bdd6a74d0aae%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 94. Ivermectin + Warfarin (caution)

- الاقتباس: Drug Interactions Post-marketing reports of increased INR (International Normalized Ratio) have been rarely reported when ivermectin was co-administered with warfarin.
- القسم في النشرة: drug_interactions
- label_set: 014e33e7-c07d-4feb-a2cf-7cd160b1facd — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22014e33e7-c07d-4feb-a2cf-7cd160b1facd%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 95. Lansoprazole + Warfarin (caution)

- الاقتباس: Warfarin Clinical Impact: Increased INR and prothrombin time in patients receiving PPIs and warfarin concomitantly.
- القسم في النشرة: drug_interactions
- label_set: 00a574e0-bd03-deea-9f85-b108f78982ba — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200a574e0-bd03-deea-9f85-b108f78982ba%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 96. Levetiracetam + Carbamazepine (caution)

- الاقتباس: Other Antiepileptic Drugs Potential drug interactions between levetiracetam and other AEDs (carbamazepine, gabapentin, lamotrigine, phenobarbital, phenytoin, primidone and valproate) were also assessed by evaluating the serum concentrations of levetiracetam and these AEDs during placebo-controlled clinical studies.
- القسم في النشرة: drug_interactions
- label_set: 08e1bfea-7f3f-42d9-823d-f75080e664ff — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2208e1bfea-7f3f-42d9-823d-f75080e664ff%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 97. Levetiracetam + Gabapentin (caution)

- الاقتباس: Other Antiepileptic Drugs Potential drug interactions between levetiracetam and other AEDs (carbamazepine, gabapentin, lamotrigine, phenobarbital, phenytoin, primidone and valproate) were also assessed by evaluating the serum concentrations of levetiracetam and these AEDs during placebo-controlled clinical studies.
- القسم في النشرة: drug_interactions
- label_set: 08e1bfea-7f3f-42d9-823d-f75080e664ff — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2208e1bfea-7f3f-42d9-823d-f75080e664ff%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 98. Levetiracetam + Warfarin (caution)

- الاقتباس: Potential pharmacokinetic interactions of or with levetiracetam were assessed in clinical pharmacokinetic studies (phenytoin, valproate, warfarin, digoxin, oral contraceptive, probenecid) and through pharmacokinetic screening in the placebo-controlled clinical studies in epilepsy patients.
- القسم في النشرة: drug_interactions
- label_set: 08e1bfea-7f3f-42d9-823d-f75080e664ff — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2208e1bfea-7f3f-42d9-823d-f75080e664ff%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 99. Levocetirizine + Azithromycin (caution)

- الاقتباس: 7.1 Antipyrine, Azithromycin, Cimetidine, Erythromycin, Ketoconazole, Theophylline, and Pseudoephedrine Pharmacokinetic interaction studies performed with racemic cetirizine demonstrated that cetirizine did not interact with antipyrine, pseudoephedrine, erythromycin, azithromycin, ketoconazole, and cimetidine.
- القسم في النشرة: drug_interactions
- label_set: 163dcce7-4535-a596-e063-6394a90a634f — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22163dcce7-4535-a596-e063-6394a90a634f%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 100. Levocetirizine + Pseudoephedrine (caution)

- الاقتباس: 7.1 Antipyrine, Azithromycin, Cimetidine, Erythromycin, Ketoconazole, Theophylline, and Pseudoephedrine Pharmacokinetic interaction studies performed with racemic cetirizine demonstrated that cetirizine did not interact with antipyrine, pseudoephedrine, erythromycin, azithromycin, ketoconazole, and cimetidine.
- القسم في النشرة: drug_interactions
- label_set: 163dcce7-4535-a596-e063-6394a90a634f — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22163dcce7-4535-a596-e063-6394a90a634f%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 101. Levofloxacin + Warfarin (caution)

- الاقتباس: (2.4, 7.1) Warfarin Effect may be enhanced.
- القسم في النشرة: drug_interactions
- label_set: 05d179f5-b200-8597-e063-6394a90a10cc — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2205d179f5-b200-8597-e063-6394a90a10cc%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 102. Levothyroxine + Calcium Carbonate (caution)

- الاقتباس: Drug or Drug Class Effect Phosphate Binders (e.g., calcium carbonate, ferrous sulfate, sevelamer, lanthanum) Phosphate binders may bind to levothyroxine.
- القسم في النشرة: drug_interactions
- label_set: 008de8fd-150f-4022-8ccb-c8bfa94875c7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22008de8fd-150f-4022-8ccb-c8bfa94875c7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 103. Levothyroxine + Carbamazepine (caution)

- الاقتباس: Other drugs: Carbamazepine Furosemide (> 80 mg IV) Heparin Hydantoins Non-Steroidal Anti-inflammatory Drugs - Fenamates These drugs may cause protein-binding site displacement.
- القسم في النشرة: drug_interactions
- label_set: 008de8fd-150f-4022-8ccb-c8bfa94875c7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22008de8fd-150f-4022-8ccb-c8bfa94875c7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 104. Levothyroxine + Dexamethasone (caution)

- الاقتباس: Glucocorticoids (e.g., Dexamethasone ≥ 4 mg/day) Short-term administration of large doses of glucocorticoids may decrease serum T3 concentrations by 30% with minimal change in serum T4 levels.
- القسم في النشرة: drug_interactions
- label_set: 008de8fd-150f-4022-8ccb-c8bfa94875c7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22008de8fd-150f-4022-8ccb-c8bfa94875c7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 105. Levothyroxine + Furosemide (caution)

- الاقتباس: Other drugs: Carbamazepine Furosemide (> 80 mg IV) Heparin Hydantoins Non-Steroidal Anti-inflammatory Drugs - Fenamates These drugs may cause protein-binding site displacement.
- القسم في النشرة: drug_interactions
- label_set: 008de8fd-150f-4022-8ccb-c8bfa94875c7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22008de8fd-150f-4022-8ccb-c8bfa94875c7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 106. Levothyroxine + Sertraline (caution)

- الاقتباس: Administration of sertraline in patients stabilized on levothyroxine sodium may result in increased levothyroxine sodium requirements.
- القسم في النشرة: drug_interactions
- label_set: 008de8fd-150f-4022-8ccb-c8bfa94875c7 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22008de8fd-150f-4022-8ccb-c8bfa94875c7%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 107. Lisinopril + Spironolactone (caution)

- الاقتباس: Potassium-sparing diuretics (spironolactone, amiloride, triamterene, and others) can increase the risk of hyperkalemia.
- القسم في النشرة: drug_interactions
- label_set: 021831ab-dfeb-40fc-aede-4aa1fbb8d918 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22021831ab-dfeb-40fc-aede-4aa1fbb8d918%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 108. Losartan Potassium + Lisinopril (caution)

- الاقتباس: The Veterans Affairs Nephropathy in Diabetes (VA NEPHRON-D) trial enrolled 1448 patients with type 2 diabetes, elevated urinary-albumin-to-creatinine ratio, and decreased estimated glomerular filtration rate (GFR 30 to 89.9 mL/min), randomized them to lisinopril or placebo on a background of losartan therapy and followed them for a median of 2.2 years.
- القسم في النشرة: drug_interactions
- label_set: 021cd76a-b093-4704-8410-5e7d01e20a54 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22021cd76a-b093-4704-8410-5e7d01e20a54%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 109. Metoclopramide + Paracetamol(Acetaminophen) (caution)

- الاقتباس: digoxin) by metoclopramide, whereas the rate and/or extent of absorption of drugs from the small bowel may be increased (e.g., acetaminophen, tetracycline, levodopa, ethanol, cyclosporine).
- القسم في النشرة: drug_interactions
- label_set: 0034a97a-fb05-418a-a234-de278907cd2a — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220034a97a-fb05-418a-a234-de278907cd2a%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 110. Metronidazole + Warfarin (caution)

- الاقتباس: Warfarin and other Oral Anticoagulants Metronidazole has been reported to potentiate the anticoagulant effect of warfarin and other oral coumarin anticoagulants, resulting in a prolongation of prothrombin time.
- القسم في النشرة: drug_interactions
- label_set: 02046a22-a5eb-4bb7-bec7-e5a2aa55e142 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202046a22-a5eb-4bb7-bec7-e5a2aa55e142%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 111. Mometasone Furoate + Clarithromycin (caution)

- الاقتباس: Caution should be exercised when considering the coadministration of ASMANEX HFA with long-term ketoconazole and other known strong CYP3A4 inhibitors (e.g., ritonavir, cobicistat-containing products, atazanavir, clarithromycin, indinavir, itraconazole, nefazodone, nelfinavir, saquinavir, telithromycin) [see Warnings and Precautions (5.6) and Clinical Pharmacology (12.3) ] .
- القسم في النشرة: drug_interactions
- label_set: 0c6d63da-41bc-4894-bead-198e66c848ac — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220c6d63da-41bc-4894-bead-198e66c848ac%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 112. Montelukast + Prednisolone (caution)

- الاقتباس: 7 DRUG INTERACTIONS No dose adjustment is needed when montelukast sodium is co-administered with theophylline, prednisone, prednisolone, oral contraceptives, terfenadine, digoxin, warfarin, gemfibrozil, itraconazole, thyroid hormones, sedative hypnotics, non-steroidal anti-inflammatory agents, benzodiazepines,
- القسم في النشرة: drug_interactions
- label_set: 04b3faff-1ea1-4d2a-aa31-9d6e742e1759 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2204b3faff-1ea1-4d2a-aa31-9d6e742e1759%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 113. Montelukast + Warfarin (caution)

- الاقتباس: 7 DRUG INTERACTIONS No dose adjustment is needed when montelukast sodium is co-administered with theophylline, prednisone, prednisolone, oral contraceptives, terfenadine, digoxin, warfarin, gemfibrozil, itraconazole, thyroid hormones, sedative hypnotics, non-steroidal anti-inflammatory agents, benzodiazepines, decongestants, and Cytochrome P450 (CYP) enzyme inducers [see
- القسم في النشرة: drug_interactions
- label_set: 04b3faff-1ea1-4d2a-aa31-9d6e742e1759 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2204b3faff-1ea1-4d2a-aa31-9d6e742e1759%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 114. Naproxen + Furosemide (caution)

- الاقتباس: Diuretics Clinical Impact: Clinical studies, as well as post-marketing observations, showed that NSAIDs reduced the natriuretic effect of loop diuretics (e.g., furosemide) and thiazide diuretics in some patients.
- القسم في النشرة: drug_interactions
- label_set: 000155a8-709c-44e5-a75f-cd890f3a7caf — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22000155a8-709c-44e5-a75f-cd890f3a7caf%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 115. Naproxen + Warfarin (caution)

- الاقتباس: Table 1: Clinically Significant Drug Interactions with naproxen Drugs That Interfere with Hemostasis Clinical Impact: • Naproxen and anticoagulants such as warfarin have a synergistic effect on bleeding.
- القسم في النشرة: drug_interactions
- label_set: 000155a8-709c-44e5-a75f-cd890f3a7caf — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22000155a8-709c-44e5-a75f-cd890f3a7caf%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 116. Omeprazole + Clopidogrel (caution)

- الاقتباس: CYP2C19 Substrates (e.g., clopidogrel, citalopram, cilostazol, phenytoin, diazepam) Clopidogrel Clinical Impact: Concomitant use of omeprazole 80 mg results in reduced plasma concentrations of the active metabolite of clopidogrel and a reduction in platelet inhibition [ see Clinical Pharmacology (12.3) ].
- القسم في النشرة: drug_interactions
- label_set: 0344268f-d8e6-48d5-b1e1-f750ed1d8a52 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220344268f-d8e6-48d5-b1e1-f750ed1d8a52%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 117. Omeprazole + Diazepam (caution)

- الاقتباس: CYP2C19 Substrates (e.g., clopidogrel, citalopram, cilostazol, phenytoin, diazepam) Clopidogrel Clinical Impact: Concomitant use of omeprazole 80 mg results in reduced plasma concentrations of the active metabolite of clopidogrel and a reduction in platelet inhibition [ see Clinical Pharmacology (12.3) ].
- القسم في النشرة: drug_interactions
- label_set: 0344268f-d8e6-48d5-b1e1-f750ed1d8a52 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220344268f-d8e6-48d5-b1e1-f750ed1d8a52%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 118. Omeprazole + Warfarin (caution)

- الاقتباس: Warfarin Clinical Impact: Increased INR and prothrombin time in patients receiving PPIs, including omeprazole, and warfarin concomitantly.
- القسم في النشرة: drug_interactions
- label_set: 0344268f-d8e6-48d5-b1e1-f750ed1d8a52 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220344268f-d8e6-48d5-b1e1-f750ed1d8a52%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 119. Ondansetron + Carbamazepine (caution)

- الاقتباس: In patients treated with potent inducers of CYP3A4 (i.e., phenytoin, carbamazepine, and rifampin), the clearance of ondansetron was significantly increased and ondansetron blood concentrations were decreased.
- القسم في النشرة: drug_interactions
- label_set: 02ddd5f5-76d3-4f1c-9af3-d39e05a19c29 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202ddd5f5-76d3-4f1c-9af3-d39e05a19c29%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 120. Ondansetron + Tramadol (caution)

- الاقتباس: 7.3 Tramadol Although no pharmacokinetic drug interaction between ondansetron and tramadol has been observed, data from 2 small trials indicate that when used together, ondansetron may increase patient-controlled administration of tramadol.
- القسم في النشرة: drug_interactions
- label_set: 02ddd5f5-76d3-4f1c-9af3-d39e05a19c29 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2202ddd5f5-76d3-4f1c-9af3-d39e05a19c29%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 121. Pantoprazole + Clopidogrel (caution)

- الاقتباس: Clopidogrel Clinical Impact: Concomitant administration of pantoprazole and clopidogrel in healthy subjects had no clinically important effect on exposure to the active metabolite of clopidogrel or clopidogrel-induced platelet inhibition [see Clinical Pharmacology ( 12.3 ) ].
- القسم في النشرة: drug_interactions
- label_set: 07ff83f9-7039-ac26-e063-6394a90a37ce — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2207ff83f9-7039-ac26-e063-6394a90a37ce%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 122. Pantoprazole + Warfarin (caution)

- الاقتباس: Warfarin Clinical Impact: Increased INR and prothrombin time in patients receiving PPIs, including pantoprazole, and warfarin concomitantly.
- القسم في النشرة: drug_interactions
- label_set: 07ff83f9-7039-ac26-e063-6394a90a37ce — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2207ff83f9-7039-ac26-e063-6394a90a37ce%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 123. Paracetamol(Acetaminophen) + Warfarin (caution)

- الاقتباس: (7.1) • Chronic oral acetaminophen use at a dose of 4000 mg/day has been shown to cause an increase in international normalized ratio (INR) in some patients who have been stabilized on sodium warfarin as an anticoagulant.
- القسم في النشرة: drug_interactions
- label_set: 0f67c1bd-915b-4681-88dd-22f5154a80b3 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220f67c1bd-915b-4681-88dd-22f5154a80b3%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 124. Potassium Chloride + Spironolactone (caution)

- الاقتباس: 7.2 Renin-angiotensin-aldosterone Inhibitors Drugs that inhibit the renin-angiotensin-aldosterone system (RAAS) including angiotensin converting enzyme (ACE) inhibitors, angiotensin receptor blockers (ARBs), spironolactone, eplerenone, or aliskiren produce potassium retention by inhibiting aldosterone production.
- القسم في النشرة: drug_interactions
- label_set: 00615fad-ad3b-46e8-a89d-48290d937ae2 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200615fad-ad3b-46e8-a89d-48290d937ae2%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 125. Pregabalin + Carbamazepine (caution)

- الاقتباس: Specifically, there are no pharmacokinetic interactions between pregabalin and the following antiepileptic drugs: carbamazepine, valproic acid, lamotrigine, phenytoin, phenobarbital, and topiramate.
- القسم في النشرة: drug_interactions
- label_set: 0101cd1f-4a95-40e9-86a8-ccde8d656e3d — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220101cd1f-4a95-40e9-86a8-ccde8d656e3d%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 126. Ranitidine + Warfarin (caution)

- الاقتباس: Warfarin: There have been reports of altered prothrombin time among patients on concomitant warfarin and ranitidine therapy.
- القسم في النشرة: drug_interactions
- label_set: fb67e8c7-b817-4253-a1a1-5ecdcee694cf — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22fb67e8c7-b817-4253-a1a1-5ecdcee694cf%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 127. Rivaroxaban + Carbamazepine (caution)

- الاقتباس: 7.3 Drugs that Induce Cytochrome P450 3A Enzymes and Drug Transport Systems Avoid concomitant use of XARELTO with drugs that are combined P-gp and strong CYP3A inducers (e.g., carbamazepine, phenytoin, rifampin, St.
- القسم في النشرة: drug_interactions
- label_set: 10db92f9-2300-4a80-836b-673e1ae91610 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2210db92f9-2300-4a80-836b-673e1ae91610%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 128. Rivaroxaban + Clarithromycin (caution)

- الاقتباس: Although clarithromycin is a combined P-gp and strong CYP3A inhibitor, pharmacokinetic data suggests that no precautions are necessary with concomitant administration with XARELTO as the change in exposure is unlikely to affect the bleeding risk [see Clinical Pharmacology (12.3) ] .
- القسم في النشرة: drug_interactions
- label_set: 10db92f9-2300-4a80-836b-673e1ae91610 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2210db92f9-2300-4a80-836b-673e1ae91610%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 129. Rivaroxaban + Clopidogrel (caution)

- الاقتباس: 7.4 Anticoagulants and NSAIDs/Aspirin Coadministration of enoxaparin, warfarin, aspirin, clopidogrel and chronic NSAID use may increase the risk of bleeding [see Clinical Pharmacology (12.3) ].
- القسم في النشرة: drug_interactions
- label_set: 10db92f9-2300-4a80-836b-673e1ae91610 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2210db92f9-2300-4a80-836b-673e1ae91610%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 130. Rivaroxaban + Warfarin (caution)

- الاقتباس: 7.4 Anticoagulants and NSAIDs/Aspirin Coadministration of enoxaparin, warfarin, aspirin, clopidogrel and chronic NSAID use may increase the risk of bleeding [see Clinical Pharmacology (12.3) ].
- القسم في النشرة: drug_interactions
- label_set: 10db92f9-2300-4a80-836b-673e1ae91610 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2210db92f9-2300-4a80-836b-673e1ae91610%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 131. Rosuvastatin + Colchicine (caution)

- الاقتباس: 7.9 Colchicine Cases of myopathy, including rhabdomyolysis, have been reported with HMG-CoA reductase inhibitors, including rosuvastatin, coadministered with colchicine, and caution should be exercised when prescribing rosuvastatin with colchicine [ see Warnings and Precautions (5.1) ].
- القسم في النشرة: drug_interactions
- label_set: 0ad5b7de-e97d-4989-91e4-edae73543896 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220ad5b7de-e97d-4989-91e4-edae73543896%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 132. Sertraline + Atenolol (caution)

- الاقتباس: Atenolol – Sertraline hydrochloride (100 mg) when administered to 10 healthy male subjects had no effect on the beta-adrenergic blocking ability of atenolol.
- القسم في النشرة: drug_interactions
- label_set: 00179766-980b-44b0-99d3-1fee2bb27e37 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200179766-980b-44b0-99d3-1fee2bb27e37%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 133. Sertraline + Carbamazepine (caution)

- الاقتباس: Drugs Metabolized by P450 3A4 –In three separate in vivo interaction studies, sertraline was co-administered with cytochrome P450 3A4 substrates, terfenadine, carbamazepine, or cisapride under steady-state conditions.
- القسم في النشرة: drug_interactions
- label_set: 00179766-980b-44b0-99d3-1fee2bb27e37 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200179766-980b-44b0-99d3-1fee2bb27e37%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 134. Sertraline + Diazepam (caution)

- الاقتباس: CNS Active Drugs –In a study comparing the disposition of intravenously administered diazepam before and after 21 days of dosing with either sertraline hydrochloride (50 to 200 mg/day escalating dose) or placebo, there was a 32% decrease relative to baseline in diazepam clearance
- القسم في النشرة: drug_interactions
- label_set: 00179766-980b-44b0-99d3-1fee2bb27e37 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200179766-980b-44b0-99d3-1fee2bb27e37%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 135. Sertraline + Fluoxetine (caution)

- الاقتباس: If concomitant treatment with sumatriptan and an SSRI (e.g., citalopram, fluoxetine, fluvoxamine, paroxetine, sertraline) is clinically warranted, appropriate observation of the patient is advised.
- القسم في النشرة: drug_interactions
- label_set: 00179766-980b-44b0-99d3-1fee2bb27e37 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200179766-980b-44b0-99d3-1fee2bb27e37%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 136. Sertraline + Warfarin (caution)

- الاقتباس: Proteins –Because sertraline is tightly bound to plasma protein, the administration of sertraline hydrochloride to a patient taking another drug which is tightly bound to protein (e.g., warfarin, digitoxin) may cause a shift in plasma concentrations potentially resulting in an adverse effect.
- القسم في النشرة: drug_interactions
- label_set: 00179766-980b-44b0-99d3-1fee2bb27e37 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200179766-980b-44b0-99d3-1fee2bb27e37%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 137. Sildenafil + Amlodipine (caution)

- الاقتباس: 7.3 Amlodipine When sildenafil 100 mg was co-administered with amlodipine (5 mg or 10 mg) to hypertensive patients, the mean additional reduction on supine blood pressure was 8 mmHg systolic and 7 mmHg diastolic [ see Warnings and Precautions (5.5) , Clinical Pharmacology (12.2) ].
- القسم في النشرة: drug_interactions
- label_set: 00ee09dd-2de0-4dc4-85f6-b51ed6eabd5b — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200ee09dd-2de0-4dc4-85f6-b51ed6eabd5b%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 138. Simvastatin + Amlodipine (caution)

- الاقتباس: For patients taking amiodarone, amlodipine, or ranolazine, do not exceed simvastatin 20 mg daily [see DOSAGE AND ADMINISTRATION ( 2.5 )] .
- القسم في النشرة: drug_interactions
- label_set: 00896fff-081d-4553-be8c-1999a8a73dda — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200896fff-081d-4553-be8c-1999a8a73dda%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 139. Simvastatin + Colchicine (caution)

- الاقتباس: Colchicine Clinical Impact: Cases of myopathy and rhabdomyolysis have been reported with concomitant use of colchicine with simvastatin.
- القسم في النشرة: drug_interactions
- label_set: 00896fff-081d-4553-be8c-1999a8a73dda — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200896fff-081d-4553-be8c-1999a8a73dda%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 140. Simvastatin + Warfarin (caution)

- الاقتباس: There are postmarketing reports of clinically evident bleeding and/or increased INR in patients taking concomitant statins and warfarin.
- القسم في النشرة: drug_interactions
- label_set: 00896fff-081d-4553-be8c-1999a8a73dda — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200896fff-081d-4553-be8c-1999a8a73dda%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 141. Spironolactone + Acetylsalicylic Acid (caution)

- الاقتباس: Acetylsalicylic Acid (ASA): ASA may reduce the efficacy of spironolactone ( 7.6 ) Abiraterone: May increase prostate-specific antigen (PSA) levels ( 7.7 ).
- القسم في النشرة: drug_interactions
- label_set: 08738ad4-1607-4d55-af71-6790477353bd — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2208738ad4-1607-4d55-af71-6790477353bd%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 142. Tamsulosin + Atenolol (caution)

- الاقتباس: 7.5 Nifedipine, Atenolol, Enalapril Dosage adjustments are not necessary when tamsulosin hydrochloride capsules are administered concomitantly with nifedipine, atenolol, or enalapril [see Clinical Pharmacology (12.3)].
- القسم في النشرة: drug_interactions
- label_set: 00097e78-9c04-4e62-8260-ddb50e9a6a93 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200097e78-9c04-4e62-8260-ddb50e9a6a93%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 143. Tamsulosin + Enalapril (caution)

- الاقتباس: 7.5 Nifedipine, Atenolol, Enalapril Dosage adjustments are not necessary when tamsulosin hydrochloride capsules are administered concomitantly with nifedipine, atenolol, or enalapril [see Clinical Pharmacology (12.3)].
- القسم في النشرة: drug_interactions
- label_set: 00097e78-9c04-4e62-8260-ddb50e9a6a93 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200097e78-9c04-4e62-8260-ddb50e9a6a93%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 144. Tamsulosin + Furosemide (caution)

- الاقتباس: 7.7 Furosemide Tamsulosin hydrochloride capsules had no effect on the pharmacodynamics (excretion of electrolytes) of furosemide.
- القسم في النشرة: drug_interactions
- label_set: 00097e78-9c04-4e62-8260-ddb50e9a6a93 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200097e78-9c04-4e62-8260-ddb50e9a6a93%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 145. Tamsulosin + Warfarin (caution)

- الاقتباس: 7.4 Warfarin A definitive drug-drug interaction study between tamsulosin hydrochloride and warfarin was not conducted.
- القسم في النشرة: drug_interactions
- label_set: 00097e78-9c04-4e62-8260-ddb50e9a6a93 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2200097e78-9c04-4e62-8260-ddb50e9a6a93%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 146. Tizanidine + Acyclovir (caution)

- الاقتباس: 7.2 Moderate or Weak CYP1A2 Inhibitors Concomitant use of tizanidine with moderate or weak CYP1A2 inhibitors (e.g., zileuton, antiarrhythmics [amiodarone, mexiletine, propafenone, and verapamil], cimetidine, famotidine, oral contraceptives, acyclovir, and ticlopidine) should be avoided.
- القسم في النشرة: drug_interactions
- label_set: 01c0d3d3-2373-a1b7-822a-80a66291a248 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201c0d3d3-2373-a1b7-822a-80a66291a248%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 147. Tizanidine + Ciprofloxacin (caution)

- الاقتباس: ( 7.2 , 12.3 ) 7.1 Strong CYP1A2 Inhibitors Concomitant use of tizanidine with strong cytochrome P450 1A2 (CYP1A2) inhibitors (e.g., fluvoxamine, ciprofloxacin) is contraindicated.
- القسم في النشرة: drug_interactions
- label_set: 01c0d3d3-2373-a1b7-822a-80a66291a248 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201c0d3d3-2373-a1b7-822a-80a66291a248%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 148. Tizanidine + Famotidine (caution)

- الاقتباس: 7.2 Moderate or Weak CYP1A2 Inhibitors Concomitant use of tizanidine with moderate or weak CYP1A2 inhibitors (e.g., zileuton, antiarrhythmics [amiodarone, mexiletine, propafenone, and verapamil], cimetidine, famotidine, oral contraceptives, acyclovir, and ticlopidine) should be avoided.
- القسم في النشرة: drug_interactions
- label_set: 01c0d3d3-2373-a1b7-822a-80a66291a248 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2201c0d3d3-2373-a1b7-822a-80a66291a248%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 149. Tramadol + Carbamazepine (caution)

- الاقتباس: Patients taking carbamazepine, a CYP3A4 inducer, may have a significantly reduced analgesic effect of tramadol.
- القسم في النشرة: drug_interactions
- label_set: 004de5a4-80f8-4040-a6ea-be5e99352a36 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22004de5a4-80f8-4040-a6ea-be5e99352a36%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 150. Tramadol + Fluoxetine (caution)

- الاقتباس: Examples Quinidine, fluoxetine, paroxetine and bupropion Inhibitors of CYP3A4 Clinical Impact: The concomitant use of tramadol hydrochloride extended-release tablets and CYP3A4 inhibitors can increase the plasma concentration of tramadol and may result in a greater amount of metabolism via CYP2D6 and greater levels of M1.
- القسم في النشرة: drug_interactions
- label_set: 004de5a4-80f8-4040-a6ea-be5e99352a36 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22004de5a4-80f8-4040-a6ea-be5e99352a36%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 151. Tramadol + Gabapentin (caution)

- الاقتباس: Examples: Benzodiazepines and other sedatives/hypnotics, anxiolytics, tranquilizers, muscle relaxants, general anesthetics, antipsychotics, gabapentinoids (gabapentin or pregabalin) , other opioids, alcohol.
- القسم في النشرة: drug_interactions
- label_set: 004de5a4-80f8-4040-a6ea-be5e99352a36 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22004de5a4-80f8-4040-a6ea-be5e99352a36%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 152. Tramadol + Pregabalin (caution)

- الاقتباس: Examples: Benzodiazepines and other sedatives/hypnotics, anxiolytics, tranquilizers, muscle relaxants, general anesthetics, antipsychotics, gabapentinoids (gabapentin or pregabalin) , other opioids, alcohol.
- القسم في النشرة: drug_interactions
- label_set: 004de5a4-80f8-4040-a6ea-be5e99352a36 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22004de5a4-80f8-4040-a6ea-be5e99352a36%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 153. Tramadol + Warfarin (caution)

- الاقتباس: Warfarin Clinical Impact: Post-marketing surveillance of tramadol has revealed rare reports of alteration of warfarin effect, including elevation of prothrombin times.
- القسم في النشرة: drug_interactions
- label_set: 004de5a4-80f8-4040-a6ea-be5e99352a36 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%22004de5a4-80f8-4040-a6ea-be5e99352a36%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 154. Valsartan + Spironolactone (caution)

- الاقتباس: lithium toxicity ( 7.4 ) 7.1 Agents Increasing Serum Potassium Concomitant use of valsartan with other agents that block the renin-angiotensin system, potassium-sparing diuretics (e.g., spironolactone, triamterene, amiloride), potassium supplements, salt substitutes containing potassium or other drugs that may increase potassium levels (e.g., heparin) may lead to increases in serum
- القسم في النشرة: drug_interactions
- label_set: 03af7d09-314a-fe85-e063-6294a90afa25 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%2203af7d09-314a-fe85-e063-6294a90afa25%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 155. Warfarin + Acyclovir (caution)

- الاقتباس: fluvastatin, fluvoxamine, metronidazole, miconazole, oxandrolone, sulfinpyrazone, tigecycline, voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin CYP1A2 acyclovir, allopurinol, caffeine, cimetidine, ciprofloxacin, disulfiram, enoxacin, famotidine, fluvoxamine, methoxsalen, mexiletine, norfloxacin, oral contraceptives, phenylpropanolamine,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 156. Warfarin + Allopurinol (caution)

- الاقتباس: fluvoxamine, metronidazole, miconazole, oxandrolone, sulfinpyrazone, tigecycline, voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin CYP1A2 acyclovir, allopurinol, caffeine, cimetidine, ciprofloxacin, disulfiram, enoxacin, famotidine, fluvoxamine, methoxsalen, mexiletine, norfloxacin, oral contraceptives, phenylpropanolamine, propafenone,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 157. Warfarin + Alprazolam (caution)

- الاقتباس: propafenone, propranolol, terbinafine, thiabendazole, ticlopidine, verapamil, zileuton montelukast, moricizine, omeprazole, phenobarbital, phenytoin, cigarette smoking CYP3A4 alprazolam, amiodarone, amlodipine, amprenavir, aprepitant, atorvastatin, atazanavir, bicalutamide, cilostazol, cimetidine, ciprofloxacin, clarithromycin, conivaptan, cyclosporine,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 158. Warfarin + Amlodipine (caution)

- الاقتباس: propranolol, terbinafine, thiabendazole, ticlopidine, verapamil, zileuton montelukast, moricizine, omeprazole, phenobarbital, phenytoin, cigarette smoking CYP3A4 alprazolam, amiodarone, amlodipine, amprenavir, aprepitant, atorvastatin, atazanavir, bicalutamide, cilostazol, cimetidine, ciprofloxacin, clarithromycin, conivaptan, cyclosporine, darunavir/ritonavir, diltiazem,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 159. Warfarin + Atorvastatin (caution)

- الاقتباس: ticlopidine, verapamil, zileuton montelukast, moricizine, omeprazole, phenobarbital, phenytoin, cigarette smoking CYP3A4 alprazolam, amiodarone, amlodipine, amprenavir, aprepitant, atorvastatin, atazanavir, bicalutamide, cilostazol, cimetidine, ciprofloxacin, clarithromycin, conivaptan, cyclosporine, darunavir/ritonavir, diltiazem, erythromycin, fluconazole, fluoxetine,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 160. Warfarin + Carbamazepine (caution)

- الاقتباس: cotrimoxazole, etravirine, fluconazole, fluvastatin, fluvoxamine, metronidazole, miconazole, oxandrolone, sulfinpyrazone, tigecycline, voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin CYP1A2 acyclovir, allopurinol, caffeine, cimetidine, ciprofloxacin, disulfiram, enoxacin, famotidine, fluvoxamine, methoxsalen, mexiletine, norfloxacin, oral
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 161. Warfarin + Ciprofloxacin (caution)

- الاقتباس: oxandrolone, sulfinpyrazone, tigecycline, voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin CYP1A2 acyclovir, allopurinol, caffeine, cimetidine, ciprofloxacin, disulfiram, enoxacin, famotidine, fluvoxamine, methoxsalen, mexiletine, norfloxacin, oral contraceptives, phenylpropanolamine, propafenone, propranolol, terbinafine, thiabendazole,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 162. Warfarin + Clarithromycin (caution)

- الاقتباس: phenytoin, cigarette smoking CYP3A4 alprazolam, amiodarone, amlodipine, amprenavir, aprepitant, atorvastatin, atazanavir, bicalutamide, cilostazol, cimetidine, ciprofloxacin, clarithromycin, conivaptan, cyclosporine, darunavir/ritonavir, diltiazem, erythromycin, fluconazole, fluoxetine, fluvoxamine, fosamprenavir, imatinib, indinavir, isoniazid, itraconazole, ketoconazole,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 163. Warfarin + Clopidogrel (caution)

- الاقتباس: that Can Increase the Risk of Bleeding Drug Class Specific Drugs Anticoagulants argatroban, dabigatran, bivalirudin, desirudin, heparin, lepirudin Antiplatelet Agents aspirin, cilostazol, clopidogrel, dipyridamole, prasugrel, ticlopidine Non-steroidal Anti-Inflammatory Agents celecoxib, diclofenac, diflunisal, fenoprofen, ibuprofen, indomethacin, ketoprofen, ketorolac, mefenamic acid,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 164. Warfarin + Escitalopram (caution)

- الاقتباس: fenoprofen, ibuprofen, indomethacin, ketoprofen, ketorolac, mefenamic acid, naproxen, oxaprozin, piroxicam, sulindac Serotonin Reuptake Inhibitors citalopram, desvenlafaxine, duloxetine, escitalopram, fluoxetine, fluvoxamine, milnacipran, paroxetine, sertraline, venlafaxine, vilazodone 7.4 Antibiotics and Antifungals There have been reports of changes in INR in patients taking warfarin
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 165. Warfarin + Famotidine (caution)

- الاقتباس: voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin CYP1A2 acyclovir, allopurinol, caffeine, cimetidine, ciprofloxacin, disulfiram, enoxacin, famotidine, fluvoxamine, methoxsalen, mexiletine, norfloxacin, oral contraceptives, phenylpropanolamine, propafenone, propranolol, terbinafine, thiabendazole, ticlopidine, verapamil, zileuton
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 166. Warfarin + Fluconazole (caution)

- الاقتباس: Table 2: Examples of CYP450 Interactions with Warfarin Enzyme Inhibitors Inducers CYP2C9 amiodarone, capecitabine, cotrimoxazole, etravirine, fluconazole, fluvastatin, fluvoxamine, metronidazole, miconazole, oxandrolone, sulfinpyrazone, tigecycline, voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 167. Warfarin + Fluoxetine (caution)

- الاقتباس: atorvastatin, atazanavir, bicalutamide, cilostazol, cimetidine, ciprofloxacin, clarithromycin, conivaptan, cyclosporine, darunavir/ritonavir, diltiazem, erythromycin, fluconazole, fluoxetine, fluvoxamine, fosamprenavir, imatinib, indinavir, isoniazid, itraconazole, ketoconazole, lopinavir/ritonavir, nefazodone, nelfinavir, nilotinib, oral contraceptives, posaconazole,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 168. Warfarin + Ibuprofen (caution)

- الاقتباس: lepirudin Antiplatelet Agents aspirin, cilostazol, clopidogrel, dipyridamole, prasugrel, ticlopidine Non-steroidal Anti-Inflammatory Agents celecoxib, diclofenac, diflunisal, fenoprofen, ibuprofen, indomethacin, ketoprofen, ketorolac, mefenamic acid, naproxen, oxaprozin, piroxicam, sulindac Serotonin Reuptake Inhibitors citalopram, desvenlafaxine, duloxetine, escitalopram,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 169. Warfarin + Metronidazole (caution)

- الاقتباس: Table 2: Examples of CYP450 Interactions with Warfarin Enzyme Inhibitors Inducers CYP2C9 amiodarone, capecitabine, cotrimoxazole, etravirine, fluconazole, fluvastatin, fluvoxamine, metronidazole, miconazole, oxandrolone, sulfinpyrazone, tigecycline, voriconazole, zafirlukast aprepitant, bosentan, carbamazepine, phenobarbital, rifampin CYP1A2 acyclovir, allopurinol, caffeine,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 170. Warfarin + Montelukast (caution)

- الاقتباس: fluvoxamine, methoxsalen, mexiletine, norfloxacin, oral contraceptives, phenylpropanolamine, propafenone, propranolol, terbinafine, thiabendazole, ticlopidine, verapamil, zileuton montelukast, moricizine, omeprazole, phenobarbital, phenytoin, cigarette smoking CYP3A4 alprazolam, amiodarone, amlodipine, amprenavir, aprepitant, atorvastatin, atazanavir, bicalutamide, cilostazol,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 171. Warfarin + Naproxen (caution)

- الاقتباس: dipyridamole, prasugrel, ticlopidine Non-steroidal Anti-Inflammatory Agents celecoxib, diclofenac, diflunisal, fenoprofen, ibuprofen, indomethacin, ketoprofen, ketorolac, mefenamic acid, naproxen, oxaprozin, piroxicam, sulindac Serotonin Reuptake Inhibitors citalopram, desvenlafaxine, duloxetine, escitalopram, fluoxetine, fluvoxamine, milnacipran, paroxetine, sertraline,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 172. Warfarin + Omeprazole (caution)

- الاقتباس: mexiletine, norfloxacin, oral contraceptives, phenylpropanolamine, propafenone, propranolol, terbinafine, thiabendazole, ticlopidine, verapamil, zileuton montelukast, moricizine, omeprazole, phenobarbital, phenytoin, cigarette smoking CYP3A4 alprazolam, amiodarone, amlodipine, amprenavir, aprepitant, atorvastatin, atazanavir, bicalutamide, cilostazol, cimetidine,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 173. Warfarin + Ranitidine (caution)

- الاقتباس: fluvoxamine, fosamprenavir, imatinib, indinavir, isoniazid, itraconazole, ketoconazole, lopinavir/ritonavir, nefazodone, nelfinavir, nilotinib, oral contraceptives, posaconazole, ranitidine, ranolazine, ritonavir, saquinavir, telithromycin, tipranavir, voriconazole, zileuton armodafinil, amprenavir, aprepitant, bosentan, carbamazepine, efavirenz, etravirine, modafinil,
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

### 174. Warfarin + Sertraline (caution)

- الاقتباس: acid, naproxen, oxaprozin, piroxicam, sulindac Serotonin Reuptake Inhibitors citalopram, desvenlafaxine, duloxetine, escitalopram, fluoxetine, fluvoxamine, milnacipran, paroxetine, sertraline, venlafaxine, vilazodone 7.4 Antibiotics and Antifungals There have been reports of changes in INR in patients taking warfarin and antibiotics or antifungals, but clinical pharmacokinetic
- القسم في النشرة: drug_interactions
- label_set: 0cbce382-9c88-4f58-ae0f-532a841e8f95 — تاريخ السحب: 2026-12-12
- المصدر: https://api.fda.gov/drug/label.json?search=set_id:%220cbce382-9c88-4f58-ae0f-532a841e8f95%22
- القرار: [ ] يتعرض  [ ] يتعرض بصياغة أهدى  [ ] يتشال

## الصفوف المستبعدة آليًا

| الدوا | مع | الدرجة | السبب |
| --- | --- | --- | --- |
| Clarithromycin | Colchicine | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Clarithromycin | Simvastatin | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Desloratadine | Loratadine | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Diclofenac Potassium | Acetylsalicylic Acid | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Diclofenac Sodium | Acetylsalicylic Acid | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Enalapril | Valsartan | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Ibuprofen | Acetylsalicylic Acid | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Lansoprazole | Amoxicillin | avoid | صف avoid (context_flag: cross_reference_only_not_a_stated_contraindication) — مش منع صريح |
| Lansoprazole | Clarithromycin | avoid | صف avoid (context_flag: cross_reference_only_not_a_stated_contraindication) — مش منع صريح |
| Lisinopril | Valsartan | avoid | صف avoid (context_flag: —) — مش منع صريح |
| Naproxen | Acetylsalicylic Acid | avoid | صف avoid (context_flag: possible_allergy_or_sensitivity_wording) — مش منع صريح |
| Omeprazole | Amoxicillin | avoid | صف avoid (context_flag: cross_reference_only_not_a_stated_contraindication) — مش منع صريح |
| Omeprazole | Clarithromycin | avoid | صف avoid (context_flag: cross_reference_only_not_a_stated_contraindication) — مش منع صريح |
| Alprazolam | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Atenolol | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Azithromycin | Colchicine | caution | صياغة نفي/غياب دليل |
| Azithromycin | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Carvedilol | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Carvedilol | Fluoxetine | caution | صياغة نفي/غياب دليل |
| Cetirizine | Azithromycin | caution | صياغة نفي/غياب دليل |
| Cetirizine | Pseudoephedrine | caution | صياغة نفي/غياب دليل |
| Clarithromycin | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Colchicine | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Desloratadine | Azithromycin | caution | صياغة نفي/غياب دليل |
| Desloratadine | Fluoxetine | caution | صياغة نفي/غياب دليل |
| Dexamethasone | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Dexamethasone | Hydrocortisone Acetate | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Diclofenac Potassium | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Diclofenac Sodium | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Digoxine | Diclofenac Potassium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Digoxine | Diclofenac Sodium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Digoxine | Metformin Hydrochloride | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Digoxine | Salbutamol | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Enalapril | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Escitalopram | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Fluconazole | Diclofenac Potassium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Fluconazole | Diclofenac Sodium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Fluconazole | Losartan Potassium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Fluoxetine | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Glimepiride | Salbutamol | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Hydrocortisone Acetate | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Insulin Glargine | Salbutamol | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Lansoprazole | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Levetiracetam | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Levofloxacin | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Lisinopril | Losartan Potassium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Methylprednisolone | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Metoclopramide | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Montelukast | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Naproxen | Diclofenac Potassium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Naproxen | Diclofenac Sodium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Naproxen | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Omeprazole | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Rivaroxaban | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Salbutamol | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Sertraline | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Sertraline | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Simvastatin | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Spironolactone | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Tamsulosin | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Tramadol | Digoxine | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Warfarin | Acetylsalicylic Acid | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Warfarin | Diclofenac Potassium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
| Warfarin | Diclofenac Sodium | caution | الاقتباس مش بيذكر الدوا التاني بالاسم |
