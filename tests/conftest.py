"""Test bootstrap: provide lightweight import stubs when optional project deps are absent.

On a normal project setup, install requirements.txt and the real packages are used.
The stubs only make offline unit tests importable in minimal environments.
"""
import importlib.util
import sys
import types


# The production tools module imports DDGS at module import time.
if importlib.util.find_spec("ddgs") is None:
    ddgs_module = types.ModuleType("ddgs")

    class _UnavailableDDGS:
        def text(self, query, max_results=5):
            raise RuntimeError("ddgs is not installed in this test environment")

    ddgs_module.DDGS = _UnavailableDDGS
    sys.modules["ddgs"] = ddgs_module


# Agent imports LangChain and the Gemini integration. Stub only when absent.
if importlib.util.find_spec("langchain") is None:
    langchain_module = types.ModuleType("langchain")
    langchain_module.__path__ = []
    langchain_tools_module = types.ModuleType("langchain.tools")

    def _tool_decorator(func=None, **kwargs):
        if func is None:
            return lambda actual_func: actual_func
        return func

    langchain_tools_module.tool = _tool_decorator
    langchain_module.tools = langchain_tools_module
    sys.modules["langchain"] = langchain_module
    sys.modules["langchain.tools"] = langchain_tools_module

if importlib.util.find_spec("langchain_google_genai") is None:
    gemini_module = types.ModuleType("langchain_google_genai")

    class _UnavailableGemini:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("langchain-google-genai is not installed")

    gemini_module.ChatGoogleGenerativeAI = _UnavailableGemini
    sys.modules["langchain_google_genai"] = gemini_module

try:
    _agents_spec = importlib.util.find_spec("langchain.agents")
except (ImportError, ModuleNotFoundError, ValueError):
    _agents_spec = None

if _agents_spec is None:
    agents_module = types.ModuleType("langchain.agents")

    def _unavailable_create_agent(*args, **kwargs):
        raise RuntimeError("LangChain is not installed")

    agents_module.create_agent = _unavailable_create_agent
    sys.modules["langchain.agents"] = agents_module
