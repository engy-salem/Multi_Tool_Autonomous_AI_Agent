"""Unit tests for calculator, local file reader, and web search tools."""
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = PROJECT_ROOT / "multi-tool-autonomous-agent"
sys.path.insert(0, str(CODE_DIR))

import tools  # noqa: E402
from tools import calculate, read_local_file, web_search  # noqa: E402


# Calculator
@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("125 * 8", "125 * 8 = 1000"),
        ("2026 - 2024", "2026 - 2024 = 2"),
        ("10 + 5", "10 + 5 = 15"),
        ("20 / 4", "20 / 4 = 5.0"),
        ("17 // 5", "17 // 5 = 3"),
        ("17 % 5", "17 % 5 = 2"),
        ("2 ** 3", "2 ** 3 = 8"),
        ("-5 + 2", "-5 + 2 = -3"),
        ("+5", "+5 = 5"),
        ("(2 + 3) * 4", "(2 + 3) * 4 = 20"),
    ],
)
def test_calculate_supported_operations(expression, expected):
    assert calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('echo test')",
        "open('secret.txt')",
        "10 > 2",
        "[1, 2, 3]",
        "x + 1",
        "lambda: 1",
    ],
)
def test_calculator_rejects_unsupported_expressions(expression):
    assert calculate(expression).startswith("Calculation failed:")


@pytest.mark.parametrize("expression", ["1 / 0", "10 // 0", "10 % 0"])
def test_calculator_handles_division_by_zero(expression):
    assert calculate(expression).startswith("Calculation failed:")


def test_calculator_rejects_excessively_large_exponent():
    result = calculate("2 ** 1001")
    assert result.startswith("Calculation failed:")
    assert "Exponent is too large" in result


def test_calculator_rejects_result_outside_allowed_range():
    result = calculate("10 ** 101")
    assert result.startswith("Calculation failed:")
    assert "allowed range" in result


def test_calculator_rejects_infinite_numeric_literal():
    assert calculate("1e309").startswith("Calculation failed:")


def test_calculator_rejects_invalid_and_empty_syntax():
    assert calculate("5 +").startswith("Calculation failed:")
    assert calculate("").startswith("Calculation failed:")


# File reader
@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    return tmp_path


def test_reader_reads_text_file(workspace):
    (workspace / "notes.txt").write_text("compound research questions", encoding="utf-8")
    assert read_local_file("notes.txt") == "compound research questions"


def test_reader_supports_markdown_and_csv(workspace):
    (workspace / "notes.md").write_text("# Notes", encoding="utf-8")
    (workspace / "data.csv").write_text("name,value\nA,1", encoding="utf-8")
    assert read_local_file("notes.md") == "# Notes"
    assert read_local_file("data.csv") == "name,value\nA,1"


def test_reader_blocks_parent_directory_traversal(workspace):
    assert read_local_file("../README.md") == "Error: Access outside the workspace is not allowed."


def test_reader_blocks_absolute_path_outside_workspace(workspace, tmp_path):
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("private", encoding="utf-8")
    assert read_local_file(str(outside)) == "Error: Access outside the workspace is not allowed."


def test_reader_rejects_unsupported_extension(workspace):
    (workspace / "script.py").write_text("print('hello')", encoding="utf-8")
    assert read_local_file("script.py") == "Error: This file type is not allowed."


def test_reader_returns_error_for_missing_file(workspace):
    assert read_local_file("missing.txt") == "Error: File not found."


def test_reader_rejects_file_larger_than_limit(workspace):
    (workspace / "large.txt").write_bytes(b"a" * 100_001)
    assert read_local_file("large.txt") == "Error: File exceeds the 100 KB limit."


def test_reader_accepts_file_at_limit(workspace):
    expected = "a" * 100_000
    (workspace / "limit.txt").write_text(expected, encoding="utf-8")
    assert read_local_file("limit.txt") == expected


def test_reader_rejects_invalid_utf8(workspace):
    (workspace / "invalid.txt").write_bytes(b"\xff\xfe\xfa")
    assert read_local_file("invalid.txt") == "Error: File must contain valid UTF-8 text."


def test_reader_reads_nested_file(workspace):
    nested = workspace / "reports"
    nested.mkdir()
    (nested / "summary.txt").write_text("Report ready", encoding="utf-8")
    assert read_local_file("reports/summary.txt") == "Report ready"


# Web search (mocked; no real network calls)
def test_web_search_formats_results(monkeypatch):
    class FakeDDGS:
        def text(self, query, max_results):
            assert query == "Python testing"
            assert max_results == 3
            return [{"title": "Pytest docs", "href": "https://docs.pytest.org/", "body": "Testing framework"}]

    monkeypatch.setattr(tools, "DDGS", FakeDDGS)
    result = web_search("Python testing", max_results=3)
    assert "Pytest docs" in result
    assert "https://docs.pytest.org/" in result
    assert "Testing framework" in result


def test_web_search_handles_empty_results(monkeypatch):
    class FakeDDGS:
        def text(self, query, max_results):
            return []
    monkeypatch.setattr(tools, "DDGS", FakeDDGS)
    assert web_search("no result") == "No search results were found."


def test_web_search_handles_provider_error(monkeypatch):
    class FakeDDGS:
        def text(self, query, max_results):
            raise RuntimeError("service unavailable")
    monkeypatch.setattr(tools, "DDGS", FakeDDGS)
    result = web_search("query")
    assert result.startswith("Web search failed: RuntimeError:")
    assert "service unavailable" in result


def test_web_search_uses_default_max_results(monkeypatch):
    class FakeDDGS:
        def text(self, query, max_results):
            assert max_results == 5
            return [{"title": "Result", "href": "https://example.com", "body": "Snippet"}]
    monkeypatch.setattr(tools, "DDGS", FakeDDGS)
    assert "Result" in web_search("query")
