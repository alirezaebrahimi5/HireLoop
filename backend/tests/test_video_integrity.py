from app.services.integrity import analyze_integrity, analyze_proctor_events


def test_proctor_screen_ai_tool_flag():
    events = [
        {"type": "screen_share_started", "detail": "shared screen"},
        {"type": "screen_ai_tool", "detail": "ChatGPT visible"},
    ]
    flags = analyze_proctor_events(events)
    assert any(f.code == "screen_ai_tool" for f in flags)


def test_proctor_excessive_tab_switching():
    events = [{"type": "tab_switch", "detail": f"switch {i}"} for i in range(9)]
    flags = analyze_proctor_events(events)
    assert any(f.code == "excessive_tab_switching" for f in flags)


def test_integrity_merges_text_and_video_flags():
    report = analyze_integrity(
        ["As an AI language model I cannot answer that."],
        None,
        [{"name": "Test", "weight": 1, "question": "Q", "skill_type": "technical"}],
        proctor_events=[{"type": "screen_ai_tool", "detail": "ChatGPT on screen"}],
    )
    assert report["video_proctoring"] is True
    codes = {f["code"] for f in report["flags"]}
    assert "ai_template_language" in codes
    assert "screen_ai_tool" in codes
    assert report["score"] < 50
