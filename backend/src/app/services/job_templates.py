"""Pre-built rubric templates per hiring vertical."""

from __future__ import annotations

from typing import Any

TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "support-specialist",
        "title": "Customer Support Specialist",
        "vertical": "support",
        "threshold": 65,
        "description": "High-volume support screening — empathy, troubleshooting, de-escalation.",
        "rubric": [
            {
                "name": "Customer empathy",
                "weight": 3,
                "skill_type": "soft",
                "question": "Describe a time you turned around an upset customer.",
            },
            {
                "name": "Problem solving",
                "weight": 2,
                "skill_type": "technical",
                "question": "Walk through how you resolved a tricky technical issue for a customer.",
            },
            {
                "name": "Communication clarity",
                "weight": 2,
                "skill_type": "soft",
                "question": "How do you explain complex issues to non-technical users?",
            },
        ],
    },
    {
        "id": "retail-associate",
        "title": "Retail Sales Associate",
        "vertical": "retail",
        "threshold": 60,
        "description": "Floor and checkout roles — customer focus, upsell, teamwork.",
        "rubric": [
            {
                "name": "Customer service",
                "weight": 3,
                "skill_type": "soft",
                "question": "Tell us about a busy shift and how you kept service quality high.",
            },
            {
                "name": "Sales mindset",
                "weight": 2,
                "skill_type": "technical",
                "question": "Give an example of recommending a product that helped the customer.",
            },
        ],
    },
    {
        "id": "warehouse-associate",
        "title": "Warehouse Associate",
        "vertical": "warehouse",
        "threshold": 58,
        "description": "Safety, reliability, and throughput for logistics hiring.",
        "rubric": [
            {
                "name": "Safety awareness",
                "weight": 3,
                "skill_type": "technical",
                "question": "How do you maintain safety during peak volume?",
            },
            {
                "name": "Reliability",
                "weight": 2,
                "skill_type": "soft",
                "question": "Describe your attendance and consistency in a prior role.",
            },
        ],
    },
    {
        "id": "software-engineer",
        "title": "Software Engineer",
        "vertical": "engineering",
        "threshold": 72,
        "description": "Technical screen — system design, code quality, collaboration.",
        "rubric": [
            {
                "name": "System design",
                "weight": 3,
                "skill_type": "technical",
                "question": "Design a scalable notification service.",
            },
            {
                "name": "Code quality",
                "weight": 2,
                "skill_type": "technical",
                "question": "Review a pull request for maintainability.",
            },
            {
                "name": "Collaboration",
                "weight": 1,
                "skill_type": "soft",
                "question": "Disagree and commit on architecture.",
            },
        ],
    },
]


def list_templates() -> list[dict[str, Any]]:
    return [
        {
            "id": t["id"],
            "title": t["title"],
            "vertical": t["vertical"],
            "threshold": t["threshold"],
            "description": t["description"],
            "criteria_count": len(t["rubric"]),
        }
        for t in TEMPLATES
    ]


def get_template(template_id: str) -> dict[str, Any] | None:
    for t in TEMPLATES:
        if t["id"] == template_id:
            return t
    return None
