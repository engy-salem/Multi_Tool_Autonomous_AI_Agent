"""Offline integration/E2E-style workflow tests; Gemini and web are mocked."""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = PROJECT_ROOT / "multi-tool-autonomous-agent"
sys.path.insert(0, str(CODE_DIR))

import tools as tools_module  # noqa: E402
agent_module = importlib.import_module("agent")


class FakeToolMessage:
    type = "tool"

    def __init__(self, content):
        self.content = content


class FakeAssistantMessage:
    type = "ai"

    def __init__(self, content, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []


class OfflineWorkflowAgent:
    """Deterministic stand-in for the LLM agent, invoking registered tools."""

    def __init__(self, registered_tools):
        self.by_name = {
            getattr(item, "name", getattr(item, "__name__", "")): item
            for item in registered_tools
        }

    @staticmethod
    def _invoke_tool(tool, args):
        if hasattr(tool, "invoke"):
            return tool.invoke(args)
        # The fallback is for the lightweight decorator stub in minimal test envs.
        return tool(**args)

    def invoke(self, payload):
        user_request = payload["messages"][0]["content"]
        assert "research" in user_request.lower()

        file_result = self._invoke_tool(
            self.by_name["file_reader_tool"], {"filename": "project_notes.txt"}
        )
        calculation_result = self._invoke_tool(
            self.by_name["calculator_tool"], {"expression": "(125 * 8) + (2026 - 2024)"}
        )
        search_result = self._invoke_tool(
            self.by_name["web_search_tool"], {"query": "official Python downloads page"}
        )

        final_text = (
            "Research summary\n"
            f"File: {file_result}\n"
            f"Calculation: {calculation_result}\n"
            f"Search: {search_result}"
        )
        return {
            "messages": [
                FakeAssistantMessage(
                    "", tool_calls=[
                        {"name": "file_reader_tool", "args": {"filename": "project_notes.txt"}},
                        {"name": "calculator_tool", "args": {"expression": "(125 * 8) + (2026 - 2024)"}},
                        {"name": "web_search_tool", "args": {"query": "official Python downloads page"}},
                    ]
                ),
                FakeToolMessage(file_result),
                FakeToolMessage(calculation_result),
                FakeToolMessage(search_result),
                FakeAssistantMessage(final_text),
            ]
        }


def test_agent_workflow_uses_file_calculator_and_search_tools(tmp_path, monkeypatch):
    # Arrange a safe, isolated workspace.
    monkeypatch.setattr(tools_module, "WORKSPACE", tmp_path)
    (tmp_path / "project_notes.txt").write_text(
        "This project handles compound research questions.", encoding="utf-8"
    )

    class FakeDDGS:
        def text(self, query, max_results):
            assert query == "official Python downloads page"
            return [{
                "title": "Python Downloads",
                "href": "https://www.python.org/downloads/",
                "body": "Official Python downloads.",
            }]

    monkeypatch.setattr(tools_module, "DDGS", FakeDDGS)
    monkeypatch.setenv("GOOGLE_API_KEY", "offline-test-key")

    # Replace the model/agent factory: no real Gemini API call is made.
    monkeypatch.setattr(agent_module, "ChatGoogleGenerativeAI", lambda **kwargs: object())
    monkeypatch.setattr(
        agent_module,
        "create_agent",
        lambda **kwargs: OfflineWorkflowAgent(kwargs["tools"]),
    )

    research_agent = agent_module.create_research_agent()
    response = research_agent.invoke({
        "messages": [{
            "role": "user",
            "content": "Read my project notes, calculate the expression, and research Python downloads.",
        }]
    })

    messages = response["messages"]
    final_answer = agent_module.format_content(messages[-1].content)

    assert "compound research questions" in final_answer
    assert "125 * 8" in final_answer
    assert "1002" in final_answer
    assert "Python Downloads" in final_answer
    assert "https://www.python.org/downloads/" in final_answer

    source_urls = agent_module.collect_source_urls(messages)
    assert "https://www.python.org/downloads/" in source_urls


def test_agent_tool_failure_does_not_break_other_tools(monkeypatch, tmp_path):
    """Tool-level error strings remain visible while other tools can still return data."""
    monkeypatch.setattr(tools_module, "WORKSPACE", tmp_path)
    missing_file_result = tools_module.read_local_file("missing.txt")
    calculation_result = tools_module.calculate("10 + 5")
    assert missing_file_result == "Error: File not found."
    assert calculation_result == "10 + 5 = 15"
