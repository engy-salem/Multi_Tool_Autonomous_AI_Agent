"""Optional real Gemini E2E smoke test.

Run explicitly with RUN_LIVE_E2E=1 and GOOGLE_API_KEY configured.
This test can make an external API request and may consume quota.
"""
import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = PROJECT_ROOT / "multi-tool-autonomous-agent"
sys.path.insert(0, str(CODE_DIR))

from agent import create_research_agent, format_content  # noqa: E402


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("RUN_LIVE_E2E") != "1" or not os.getenv("GOOGLE_API_KEY"),
    reason="Set RUN_LIVE_E2E=1 and GOOGLE_API_KEY to run the live Gemini E2E test.",
)
def test_live_gemini_agent_answers_simple_calculation():
    agent = create_research_agent()
    response = agent.invoke({
        "messages": [{"role": "user", "content": "Use the calculator tool to calculate 19 * 7. State the result."}]
    })
    messages = response["messages"]
    answer = format_content(messages[-1].content)
    assert "133" in answer
