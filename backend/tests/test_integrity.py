from app.services.integrity import analyze_integrity
from app.services.scoring import (
    CriterionResult,
    aggregate,
    aggregate_by_skill,
    infer_skill_type,
    score_answer,
)

TECH_CRITERION = {
    "name": "System design",
    "weight": 3,
    "question": "Design a scalable notification service.",
    "skill_type": "technical",
}
SOFT_CRITERION = {
    "name": "Collaboration",
    "weight": 2,
    "question": "Describe disagreeing and committing on architecture.",
    "skill_type": "soft",
}
RESUME = (
    "Built Python APIs serving 2M requests daily. Led incident response and mentored "
    "engineers on system design and reliability."
)


def test_infer_skill_type_from_tag():
    assert infer_skill_type(TECH_CRITERION) == "technical"
    assert infer_skill_type(SOFT_CRITERION) == "soft"


def test_infer_skill_type_heuristic():
    assert infer_skill_type({"name": "Customer empathy", "weight": 1, "question": "..."}) == "soft"
    assert (
        infer_skill_type({"name": "SQL fluency", "weight": 1, "question": "Debug a query."})
        == "technical"
    )


def test_resume_boosts_relevant_answer():
    answer = (
        "I designed Python APIs with incident response playbooks and mentored engineers "
        "on reliability across three production systems over 12 months, improving uptime "
        "by 15 percent."
    )
    without = score_answer(answer, TECH_CRITERION)
    with_resume = score_answer(answer, TECH_CRITERION, RESUME)
    assert with_resume.score >= without.score
    assert "resume" in with_resume.reasoning.lower()


def test_aggregate_by_skill_splits_scores():
    results = [
        CriterionResult("System design", 3, 90, "", "technical"),
        CriterionResult("Collaboration", 2, 60, "", "soft"),
    ]
    tech, soft = aggregate_by_skill(results)
    assert tech == 90.0
    assert soft == 60.0
    assert aggregate(results) == 78.0


def test_integrity_flags_ai_language():
    report = analyze_integrity(
        ["As an AI language model I cannot provide personal experience but certainly!"],
        None,
        [TECH_CRITERION],
    )
    assert report["score"] < 100
    assert any(f["code"] == "ai_template_language" for f in report["flags"])


def test_integrity_flags_resume_verbatim():
    long_block = RESUME * 2
    report = analyze_integrity([long_block], RESUME, [TECH_CRITERION])
    assert any(f["code"] == "resume_verbatim" for f in report["flags"])


def test_integrity_clean_for_normal_answers():
    answers = [
        "I led system design for a notification pipeline using queues and idempotent workers.",
        "I disagreed on schema choice, documented tradeoffs, and committed after alignment.",
    ]
    report = analyze_integrity(answers, RESUME, [TECH_CRITERION, SOFT_CRITERION])
    assert report["risk_level"] in ("clean", "low")
    assert report["score"] >= 70
