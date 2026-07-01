from app.services.scoring import aggregate, decide, score_answer

CRITERION = {"name": "Customer empathy", "weight": 3,
             "question": "Describe a time you turned around an upset customer."}


def test_score_answer_is_deterministic():
    answer = "I calmed an upset customer over 2 calls and improved their experience."
    a = score_answer(answer, CRITERION)
    b = score_answer(answer, CRITERION)
    assert a == b
    assert 0 <= a.score <= 100
    assert a.reasoning


def test_empty_answer_scores_zero():
    result = score_answer("", CRITERION)
    assert result.score == 0.0
    assert "No answer" in result.reasoning


def test_strong_answer_beats_weak():
    strong = score_answer(
        "I turned around an upset customer over 3 calls, improving satisfaction by 30 "
        "percent through empathy and clear problem solving across the whole issue.",
        CRITERION,
    )
    weak = score_answer("no", CRITERION)
    assert strong.score > weak.score


def test_aggregate_is_weighted():
    from app.services.scoring import CriterionResult

    results = [
        CriterionResult("A", weight=3, score=90, reasoning=""),
        CriterionResult("B", weight=1, score=50, reasoning=""),
    ]
    # (90*3 + 50*1) / 4 = 80
    assert aggregate(results) == 80.0


def test_decide_bands():
    assert decide(70, threshold=65, review_band=15) == "advance"
    assert decide(55, threshold=65, review_band=15) == "review"
    assert decide(40, threshold=65, review_band=15) == "reject"
