"""المقارنة (القسم 6): الاتفاق بس هو اللي بيتعرض، وأي اختلاف بيروح unclear."""

from app.contract import Medicine, Reading
from app.core.consensus import ProviderAnswer, compare, confidence_for

AUGMENTIN = {
    "name": "Augmentin",
    "strength": "1 gm",
    "form": "Tab",
    "dose": "1 tablet",
    "frequency": "1-0-1",
    "duration": "7 days",
}
PANADOL = {
    "name": "Panadol",
    "strength": "500 mg",
    "form": "Tab",
    "dose": "1 tablet",
    "frequency": "every 6 hours",
    "duration": "",
}


def answer(provider: str, medicines: list[dict], unclear: list[str] | None = None) -> ProviderAnswer:
    return ProviderAnswer(
        provider=provider,
        model="test-model",
        reading=Reading(
            medicines=[Medicine(**medicine) for medicine in medicines],
            unclear=unclear or [],
        ),
    )


def failed(provider: str, kind: str = "service") -> ProviderAnswer:
    return ProviderAnswer(provider=provider, model="test-model", error="boom", error_kind=kind)


def test_three_of_three_agree_keeps_row():
    result = compare(
        [answer("a", [AUGMENTIN, PANADOL]), answer("b", [AUGMENTIN, PANADOL]), answer("c", [AUGMENTIN, PANADOL])],
        consensus_min=2,
    )
    assert [row.name for row in result.medicines] == ["Augmentin", "Panadol"]
    assert all(row.frequency for row in result.medicines)
    assert result.unclear == []
    assert result.providers_ok == 3


def test_two_of_three_keeps_row_and_disagreed_field_goes_unclear():
    different = {**PANADOL, "frequency": "3 times daily"}
    result = compare(
        [answer("a", [AUGMENTIN, PANADOL]), answer("b", [AUGMENTIN, PANADOL]), answer("c", [AUGMENTIN, different])],
        consensus_min=2,
    )
    assert len(result.medicines) == 2
    panadol = result.medicines[1]
    assert panadol.name == "Panadol"
    assert panadol.frequency == ""  # مش بنختار قيمة لوحدنا
    assert panadol.fields_agreed["frequency"] is False
    assert any("عدد المرات" in item.text for item in result.unclear)
    unclear_field = next(item for item in result.unclear if "عدد المرات" in item.text)
    assert unclear_field.readings == {
        "a": "every 6 hours",
        "b": "every 6 hours",
        "c": "3 times daily",
    }


def test_no_agreement_means_no_rows_only_unclear():
    sirdalud = {**PANADOL, "name": "Sirdalud", "strength": "2 mg"}
    voltaren = {**PANADOL, "name": "Voltaren", "strength": "", "form": "Oint"}
    result = compare(
        [answer("a", [sirdalud]), answer("b", [voltaren]), answer("c", [])], consensus_min=2
    )
    assert result.medicines == []
    assert {item.text for item in result.unclear} == {"Sirdalud", "Voltaren"}
    assert all(item.reason == "قراءة واحدة فقط" for item in result.unclear)


def test_one_provider_failed_still_two_of_three():
    result = compare(
        [answer("a", [AUGMENTIN]), answer("b", [AUGMENTIN]), failed("c")], consensus_min=2
    )
    assert len(result.medicines) == 1
    assert result.providers_ok == 2
    assert result.providers_failed == 1


def test_single_reading_goes_entirely_to_unclear():
    result = compare([answer("a", [AUGMENTIN]), failed("b"), failed("c")], consensus_min=2)
    assert result.medicines == []
    assert result.unclear[0].reason == "قراءة واحدة فقط"
    assert any("قراءة واحدة فقط" in note for note in result.notes)


def test_provider_unclear_lines_are_kept():
    result = compare(
        [
            answer("a", [AUGMENTIN], unclear=["Stopadol C?ld 1x3"]),
            answer("b", [AUGMENTIN], unclear=["Dr. name"]),
            answer("c", [AUGMENTIN]),
        ],
        consensus_min=2,
    )
    texts = {item.text for item in result.unclear}
    assert "Stopadol C?ld 1x3" in texts and "Dr. name" in texts


def test_brand_family_names_group_together():
    advance = {**PANADOL, "name": "Panadol Advance"}
    result = compare(
        [answer("a", [PANADOL]), answer("b", [advance]), answer("c", [PANADOL])], consensus_min=2
    )
    assert len(result.medicines) == 1


def test_a_name_family_with_a_distinguishing_marker_is_not_one_row():
    """P1-6: Ketofan و Ketofan Plus منتجين مختلفين، مش سطر واحد.

    قبل الإصلاح: سطر واحد `Ketofan` بثلاث providers وثقة medium ومفيش unclear.
    """
    ketofan = {**PANADOL, "name": "Ketofan", "strength": "100 mg"}
    plus = {**PANADOL, "name": "Ketofan Plus", "strength": "100 mg"}
    result = compare(
        [answer("a", [ketofan]), answer("b", [plus]), answer("c", [ketofan])], consensus_min=2
    )
    assert [row.name for row in result.medicines] == ["Ketofan"]
    assert result.medicines[0].providers == ["a", "c"]
    assert [item.text for item in result.unclear] == ["Ketofan Plus"]
    assert result.medicines[0].confidence == "medium"


def test_a_different_number_in_the_name_is_not_one_row():
    low = {**PANADOL, "name": "Ketofan 100"}
    high = {**PANADOL, "name": "Ketofan 200"}
    result = compare(
        [answer("a", [low]), answer("b", [high]), answer("c", [low])], consensus_min=2
    )
    assert [row.name for row in result.medicines] == ["Ketofan 100"]
    assert [item.text for item in result.unclear] == ["Ketofan 200"]


def test_every_distinguishing_marker_splits_the_family():
    base = {**PANADOL, "name": "Ketofan"}
    for marker in ("SR", "MR", "XR", "CR", "Forte", "Plus", "Duo", "Retard", "Max", "Junior", "Baby", "Infant", "Adult"):
        other = {**PANADOL, "name": f"Ketofan {marker}"}
        result = compare([answer("a", [base]), answer("b", [other])], consensus_min=2)
        # قراية واحدة لكل منتج: مفيش سطر، والاتنين في unclear
        assert result.medicines == [], marker
        assert sorted(item.text for item in result.unclear) == sorted(["Ketofan", f"Ketofan {marker}"]), marker


def test_rows_follow_page_order():
    result = compare(
        [answer("a", [PANADOL, AUGMENTIN]), answer("b", [PANADOL, AUGMENTIN])], consensus_min=2
    )
    assert [row.name for row in result.medicines] == ["Panadol", "Augmentin"]


def test_confidence_follows_agreement_and_database_match():
    result = compare(
        [answer("a", [AUGMENTIN]), answer("b", [AUGMENTIN]), answer("c", [AUGMENTIN])],
        consensus_min=2,
    )
    row = result.medicines[0]
    assert confidence_for(row, "exact", 3) == "high"
    assert confidence_for(row, "fuzzy", 3) == "medium"
    assert confidence_for(row, None, 3) == "medium"

    # قراءتين بس، واتفقوا على الاسم والتركيز، والاسم exact: دي أقوى إشارة
    # متاحة في الإعداد ده، فالثقة high (المقارنة بعدد اللي ردّ مش برقم ثابت)
    two = compare([answer("a", [AUGMENTIN]), answer("b", [AUGMENTIN])], consensus_min=2)
    assert confidence_for(two.medicines[0], "exact", 2) == "high"

    # تلاتة ردّوا، اتنين منهم بس اتفقوا على السطر ده: مش إجماع، فمتوسطة
    assert confidence_for(two.medicines[0], "exact", 3) == "medium"
    # قراءة واحدة: low مهما كان الاسم مطابق
    assert confidence_for(two.medicines[0], "exact", 1) == "low"
