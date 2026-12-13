"""المرحلة التانية: اختيار الاسم من مرشحين القاعدة، من غير تخمين."""

from __future__ import annotations

import asyncio

import pytest

from app.core.rerank import build_prompt, decide, pick
from app.core.validate import MedicineDB
from app.providers.mock import MockProvider
from tests.conftest import make_image

READ_NEAR_MISS = (
    '{"medicines":[{"name":"Panadl","strength":"500 mg","form":"Tab","dose":"1 tablet",'
    '"frequency":"twice daily","duration":""}],"unclear":[],"notes":"near miss"}'
)


def contract(name: str, notes: str = "") -> str:
    return (
        '{"medicines":[{"name":"' + name + '","strength":"","form":"","dose":"",'
        '"frequency":"","duration":""}],"unclear":[],"notes":"' + notes + '"}'
    )


@pytest.fixture
def db():
    from tests.conftest import MEDS_DB

    return MedicineDB(MEDS_DB)


def run_with_rerank(client, ask_reply: str, variant: str = "agree"):
    with client(variant) as api:
        api.app.state.providers = [
            MockProvider("mock-a", raw=READ_NEAR_MISS, raw_ask=ask_reply),
            MockProvider("mock-b", raw=READ_NEAR_MISS, raw_ask=ask_reply),
        ]
        return api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )


def test_candidate_found_and_chosen(client):
    response = run_with_rerank(client, contract("Panadol 500 mg", "same product"))
    assert response.status_code == 200
    body = response.json()
    row = body["medicines"][0]
    # الاسم من القاعدة، والمقروء لسه موجود ومش متغير في الخفا
    assert row["read_name"] == "Panadl"
    assert row["name"] == "Panadol 500 mg"
    assert "القاعدة" in row["note"] and "Panadl" in row["note"]
    assert row["validation"]["status"] == "in_db"
    assert body["stats"]["rerank"]["asked"] == 1
    assert body["stats"]["rerank"]["accepted"] == 1
    assert body["stats"]["rerank"]["rejected"] == 0


def test_no_candidate_matches_keeps_the_read_name_and_goes_to_unclear(client):
    response = run_with_rerank(client, '{"medicines":[],"unclear":["none"],"notes":"not the same"}')
    assert response.status_code == 200
    body = response.json()
    row = body["medicines"][0]
    assert row["name"] == "Panadl"  # زي ما اتقرا، مفيش تبديل
    unclear = {item["text"]: item for item in body["unclear"]}
    assert "Panadl: الاسم" in unclear
    assert "Panadol 500 mg" in unclear["Panadl: الاسم"]["reason"]
    assert body["stats"]["rerank"]["rejected"] == 1
    assert body["stats"]["rerank"]["accepted"] == 0


def test_answer_outside_the_candidate_list_is_refused(client):
    response = run_with_rerank(client, contract("Amoxicillin 500 mg", "invented"))
    assert response.status_code == 200
    body = response.json()
    row = body["medicines"][0]
    assert row["name"] == "Panadl"
    assert row["read_name"] == "Panadl"
    assert body["stats"]["rerank"]["accepted"] == 0
    assert body["stats"]["rerank"]["rejected"] == 1


def test_rerank_can_be_switched_off(client, monkeypatch):
    monkeypatch.setenv("DB_RERANK", "off")
    response = run_with_rerank(client, contract("Panadol 500 mg"))
    body = response.json()
    assert body["stats"]["rerank"]["enabled"] is False
    assert body["stats"]["rerank"]["asked"] == 0
    assert body["medicines"][0]["name"] == "Panadl"


def test_rerank_respects_total_request_timeout(client, monkeypatch):
    with client("agree") as api:
        api.app.state.settings.total_timeout_s = 1
        providers = [
            MockProvider("mock-a", raw=READ_NEAR_MISS, raw_ask=contract("Panadol 500 mg")),
            MockProvider("mock-b", raw=READ_NEAR_MISS, raw_ask=contract("Panadol 500 mg")),
        ]

        async def slow_ask(_prompt):
            await asyncio.sleep(2)

        for provider in providers:
            provider.ask = slow_ask
        api.app.state.providers = providers
        response = api.post(
            "/api/v1/read", files={"image": ("rx.png", make_image(), "image/png")}, data={}
        )

    assert response.status_code == 200
    body = response.json()
    assert body["stats"]["rerank"]["timed_out"] == 1
    assert body["medicines"][0]["name"] == "Panadl"


def test_pick_rejects_a_name_that_is_not_in_the_list():
    candidates = [{"name": "Panadol 500 mg", "strength": "", "form": "Tab"}]
    chosen, reason = pick(contract("Augmentin 1 gm"), candidates)
    assert chosen is None and "مش في قايمة المرشحين" in reason


def test_pick_accepts_a_listed_name_case_and_space_insensitively():
    candidates = [{"name": "Panadol 500 mg", "strength": "", "form": "Tab"}]
    chosen, reason = pick(contract("panadol  500 MG"), candidates)
    assert chosen == "Panadol 500 mg" and reason == ""


def test_decide_needs_a_confirmed_database_match(db):
    validation = {
        "status": "not_in_db",
        "candidates": [{"name": "Panadol 500 mg", "strength": "", "form": "Tab"}],
    }
    decision = decide("Panadl", "500 mg", "Tab", validation, contract("Panadol 500 mg"), db)
    assert decision.accepted and decision.chosen == "Panadol 500 mg"


def test_decide_refuses_when_the_form_contradicts_the_candidate(db):
    # الشكل اللي اتقرا شراب، والمرشح أقراص: الاختيار مش مؤكد
    validation = {
        "status": "not_in_db",
        "candidates": [{"name": "Panadol 500 mg", "strength": "", "form": "Tab"}],
    }
    decision = decide("Panadl", "500 mg", "Syr", validation, contract("Panadol 500 mg"), db)
    assert not decision.accepted
    assert "الشكل" in decision.reason


def test_prompt_lists_candidates_and_forbids_invention():
    prompt = build_prompt(
        "Panadl", "500 mg", "Tab", [{"name": "Panadol 500 mg", "strength": "", "form": "Tab"}]
    )
    assert "Panadol 500 mg" in prompt and "Panadl" in prompt
    assert "Never write a product that is not in the list" in prompt
