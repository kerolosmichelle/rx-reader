"""عقد الـ JSON (القسم 5)."""

import pytest

from app.contract import ContractError, Medicine, Reading, coerce_reading, dump_contract, extract_block, parse_reading

GOOD = """RX_BEGIN
{"medicines":[{"name":"Augmentin","strength":"1 gm","form":"Tab","dose":"1 tablet","frequency":"1-0-1","duration":"7 days"}],"unclear":[],"notes":"after food"}
RX_END"""


def test_parses_clean_block():
    reading = parse_reading(GOOD)
    assert reading.medicines[0].name == "Augmentin"
    assert reading.notes == "after food"


def test_parses_plain_json_from_structured_model_output():
    raw = GOOD.split("\n", 1)[1].rsplit("\n", 1)[0]
    assert parse_reading(raw).medicines[0].name == "Augmentin"


def test_ignores_text_around_block():
    raw = "Sure! Here is the result:\n```json\n" + GOOD + "\n```\nHope it helps."
    assert extract_block(raw).startswith("{")
    assert parse_reading(raw).medicines[0].frequency == "1-0-1"


def test_missing_block_fails():
    with pytest.raises(ContractError):
        parse_reading("I cannot read this image.")


def test_invalid_json_fails():
    with pytest.raises(ContractError):
        parse_reading("RX_BEGIN\n{not json}\nRX_END")


def test_missing_key_fails():
    raw = 'RX_BEGIN\n{"medicines":[{"name":"X"}],"unclear":[],"notes":""}\nRX_END'
    with pytest.raises(ContractError):
        parse_reading(raw)


def test_null_value_fails():
    raw = (
        'RX_BEGIN\n{"medicines":[{"name":"X","strength":null,"form":"","dose":"",'
        '"frequency":"","duration":""}],"unclear":[],"notes":""}\nRX_END'
    )
    with pytest.raises(ContractError):
        parse_reading(raw)


def test_extra_keys_are_stripped_and_logged():
    raw = (
        'RX_BEGIN\n{"medicines":[{"name":"X","strength":"","form":"","dose":"","frequency":"",'
        '"duration":"","confidence":"high"}],"unclear":[],"notes":"","model":"x"}\nRX_END'
    )
    reading = parse_reading(raw)
    assert reading.stripped_keys == ["medicines[0].confidence", "model"]
    assert reading.medicines[0].name == "X"


def test_dump_roundtrip():
    reading = Reading(medicines=[Medicine(name="Panadol")], unclear=["x?"], notes="n")
    assert parse_reading(dump_contract(reading)).medicines[0].name == "Panadol"


def test_coerce_reading_from_plain_dict():
    reading = coerce_reading({"medicines": [{"name": "Panadol"}], "unclear": [], "notes": ""})
    assert reading.medicines[0].name == "Panadol"


# --- أشكال الرد المقبولة (بق صار في الإنتاج: Gemini رجّع JSON من غير علامات) ---

BARE = ('{"medicines":[{"name":"Sirdalud","strength":"2 mg","form":"Tab","dose":"",'
        '"frequency":"twice daily","duration":""}],"unclear":[],"notes":"synthetic"}')

FENCED = "```json\n" + BARE + "\n```"


def test_accepts_bare_json_without_markers():
    reading = parse_reading(BARE)
    assert reading.medicines[0].name == "Sirdalud"
    assert reading.notes == "synthetic"


def test_accepts_fenced_json_without_markers():
    reading = parse_reading(FENCED)
    assert reading.medicines[0].frequency == "twice daily"


def test_accepts_prose_around_json():
    raw = "Sure, here is the reading you asked for:\n" + BARE + "\nLet me know if you need anything else."
    assert parse_reading(raw).medicines[0].name == "Sirdalud"


def test_accepts_block_without_end_marker():
    # الرد ممكن يتقطع قبل RX_END، أو الموديل ينساه: الحمولة لسه صالحة
    raw = "RX_BEGIN\n" + BARE + "\n"
    assert parse_reading(raw).medicines[0].name == "Sirdalud"


def test_braces_inside_strings_do_not_break_extraction():
    raw = ('{"medicines":[{"name":"Augmentin {500}","strength":"","form":"","dose":"",'
           '"frequency":"","duration":""}],"unclear":["say \\"hi\\" {x}"],"notes":"a } b"}')
    reading = parse_reading("noise " + raw + " noise")
    assert reading.medicines[0].name == "Augmentin {500}"
    assert reading.unclear == ['say "hi" {x}']


def test_prose_with_broken_json_still_fails():
    with pytest.raises(ContractError):
        parse_reading("Here you go:\n```json\n{not json, sorry}\n```")


def test_broken_json_after_good_prose_fails():
    with pytest.raises(ContractError):
        parse_reading('I could not read it. {"medicines": [}')


def test_missing_key_fails_even_when_wrapped_in_prose():
    raw = 'Here: {"medicines":[{"name":"X"}],"unclear":[]} done'
    with pytest.raises(ContractError):
        parse_reading(raw)


def test_error_message_describes_shape_without_content():
    raw = FENCED.replace('"notes":"synthetic"', '"notes":5')
    with pytest.raises(ContractError) as excinfo:
        parse_reading(raw)
    message = str(excinfo.value)
    assert "has_begin=False" in message and "fenced=True" in message
    assert "Sirdalud" not in message  # مفيش نص روشتة في رسالة الخطأ


def test_extract_block_returns_bare_json_too():
    assert extract_block(BARE).startswith("{")
