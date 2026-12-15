"""Unit tests for agent helper functions and agent construction."""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = PROJECT_ROOT / "multi-tool-autonomous-agent"
sys.path.insert(0, str(CODE_DIR))
agent_module = importlib.import_module("agent")


def test_format_content_from_string():
    assert agent_module.format_content("  hello  ") == "hello"


def test_format_content_from_list_of_text_blocks():
    content = [{"text": "first"}, "second", {"image": "ignored"}]
    assert agent_module.format_content(content) == "first\nsecond"


def test_format_content_fallback_for_other_types():
    assert agent_module.format_content(123) == "123"


def test_extract_urls_returns_unique_urls_and_trims_punctuation():
    text = "See https://example.com/page. Also [docs](https://docs.example.com/a) and https://example.com/page."
    assert agent_module.extract_urls(text) == [
        "https://docs.example.com/a",
        "https://example.com/page",
    ]


def test_extract_urls_handles_parentheses_in_url():
    assert agent_module.extract_urls("https://example.com/a_(b)") == ["https://example.com/a_(b)"]


def test_clean_final_answer_converts_markdown_links():
    text = "Read [Python](https://python.org) and \\*notes\\*."
    result = agent_module.clean_final_answer(text)
    assert "https://python.org" in result
    assert "[Python]" not in result
    assert "*notes*" in result


def test_collect_source_urls_from_tool_and_final_messages():
    messages = [
        SimpleNamespace(type="tool", content="Found https://source.example/page."),
        SimpleNamespace(type="ai", content="Read https://final.example/docs"),
    ]
    assert agent_module.collect_source_urls(messages) == [
        "https://source.example/page",
        "https://final.example/docs",
    ]


def test_collect_source_urls_deduplicates():
    messages = [
        SimpleNamespace(type="tool", content="https://same.example"),
        SimpleNamespace(type="ai", content="https://same.example"),
    ]
    assert agent_module.collect_source_urls(messages) == ["https://same.example"]


def test_create_agent_requires_google_api_key(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(EnvironmentError, match="GOOGLE_API_KEY is missing"):
        agent_module.create_research_agent()


def test_create_research_agent_registers_all_tools(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key-not-a-real-secret")
    llm_marker = object()
    captured = {}

    class FakeChatModel:
        def __init__(self, **kwargs):
            captured["llm_kwargs"] = kwargs

    def fake_create_agent(**kwargs):
        captured.update(kwargs)
        return "fake-agent-instance"

    monkeypatch.setattr(agent_module, "ChatGoogleGenerativeAI", FakeChatModel)
    monkeypatch.setattr(agent_module, "create_agent", fake_create_agent)

    result = agent_module.create_research_agent()

    assert result == "fake-agent-instance"
    assert captured["llm_kwargs"]["model"] == "gemini-3.5-flash-lite"
    assert len(captured["tools"]) == 3
    names = {getattr(item, "name", getattr(item, "__name__", "")) for item in captured["tools"]}
    assert names == {"web_search_tool", "calculator_tool", "file_reader_tool"}
    assert "multiple tools" in captured["system_prompt"].lower()
