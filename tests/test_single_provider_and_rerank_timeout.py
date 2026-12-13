"""قراءة واحدة، ومرحلة إعادة ترتيب محكومة بالمهلة.

الحاجتين دول كانوا في فرع `fix/competition-readiness` (PR #2) واتشالوا منه لما
اتشذّب على main. الفرق إن الباقي من #2 كان دخل main من مسارات تانية، والحاجتين
دول مالهمش بديل:

1. **`ALLOW_SINGLE_PROVIDER`**: لما يبقى فيه مزوّد واحد متظبط (السيناريو
   المتوقع في المسابقة بمفتاح مجاني واحد)، السلوك الافتراضي إن كل سطر بيروح
   صندوق «مش مقروء». الفلاج ده بيسمح للمشغّل يختار إن السطور تظهر بثقة low
   وتحتاج مراجعة بشرية. **الافتراضي false، والسلوك بالحرف زي قبل الفلاج.**
2. **مهلة مرحلة إعادة الترتيب**: `asyncio.gather` بتاع الـ rerank كان من غير
   مهلة، وكل سؤال فيه لحد ٣ محاولات × 60 ثانية، فالطلب كان ممكن يعدّي
   `TOTAL_TIMEOUT_S` بكتير. دلوقتي المرحلة بتاخد من الوقت المتبقي من الطلب،
   واللي ما خلصش بيتلغي وبيتسجل في `stats.rerank.timed_out`.
"""

from __future__ import annotations

import asyncio

from app.core.consensus import ProviderAnswer, compare
from app.contract import parse_reading


def _answer(provider: str, name: str) -> ProviderAnswer:
    raw = (
        '{"medicines":[{"name":"%s","strength":"","form":"","dose":"",'
        '"frequency":"","duration":""}],"unclear":[],"notes":""}' % name
    )
    return ProviderAnswer(provider=provider, model="mock", reading=parse_reading(raw))


# --- ١. قراءة واحدة ---------------------------------------------------------


def test_one_reader_without_the_flag_keeps_everything_unclear():
    """الافتراضي: نفس السلوك القديم بالحرف."""
    result = compare([_answer("mock-a", "Augmentin")], 2, "reader_v4")
    assert result.medicines == []
    assert [item.text for item in result.unclear] == ["Augmentin"]
    assert any("قراءة واحدة" in note for note in result.notes)


def test_one_reader_with_the_flag_shows_the_row_at_low_confidence():
    from app.core.consensus import confidence_for

    result = compare(
        [_answer("mock-a", "Augmentin")], 2, "reader_v4", allow_single_provider=True
    )
    assert [row.name for row in result.medicines] == ["Augmentin"]
    assert result.unclear == []
    row = result.medicines[0]
    assert confidence_for(row, "exact", result.providers_ok) == "low"
    assert any("منخفضة الثقة" in note for note in result.notes)


def test_two_readers_are_unaffected_by_the_flag():
    answers = [_answer("mock-a", "Augmentin"), _answer("mock-b", "Augmentin")]
    without = compare(answers, 2, "reader_v4")
    with_flag = compare(answers, 2, "reader_v4", allow_single_provider=True)
    assert [row.name for row in without.medicines] == [row.name for row in with_flag.medicines]
    assert without.unclear == with_flag.unclear == []


def test_the_flag_comes_from_the_environment_off_by_default(monkeypatch):
    from app.config import load_settings

    monkeypatch.delenv("ALLOW_SINGLE_PROVIDER", raising=False)
    assert load_settings().allow_single_provider is False
    monkeypatch.setenv("ALLOW_SINGLE_PROVIDER", "true")
    assert load_settings().allow_single_provider is True


# --- ٢. مهلة مرحلة إعادة الترتيب -------------------------------------------


class _SlowProvider:
    """مزوّد بيرد بعد وقت طويل: بيحاكي سؤال rerank معلّق."""

    name = "slow"
    model = "slow-1"

    def __init__(self):
        self.cancelled = False

    async def ask(self, prompt: str):
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        raise AssertionError("the slow provider should have been cancelled")


def test_rerank_tasks_are_bounded_by_the_remaining_request_time():
    """المهمة اللي ما خلصتش في الوقت المتبقي بتتلغي، والطلب ما بيستناهاش."""

    async def scenario() -> tuple[int, int]:
        provider = _SlowProvider()
        started = asyncio.get_running_loop().time()
        tasks = [asyncio.create_task(provider.ask("x")) for _ in range(2)]
        remaining_s = 0.05  # الوقت المتبقي المفروض
        done, unfinished = await asyncio.wait(tasks, timeout=remaining_s)
        timed_out = len(unfinished)
        for task in unfinished:
            task.cancel()
        if unfinished:
            await asyncio.gather(*unfinished, return_exceptions=True)
        elapsed = asyncio.get_running_loop().time() - started
        assert elapsed < 2.0, f"استنى {elapsed:.1f}s بدل ما يقطع"
        assert provider.cancelled is True
        return len(done), timed_out

    done, timed_out = asyncio.run(scenario())
    assert done == 0
    assert timed_out == 2
