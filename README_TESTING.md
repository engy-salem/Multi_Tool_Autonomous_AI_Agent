# Complete Testing Suite

This folder is designed to be copied into the root of the existing repository. It adds:

- Unit tests for Calculator, File Reader, Web Search, and agent helper functions.
- Agent-construction tests that verify the API-key guard and tool registration.
- Offline integration/workflow tests that exercise all three registered tools together.
- An optional live Gemini end-to-end smoke test.
- A GitHub Actions workflow that runs the offline test suite on pushes and pull requests.

## Project layout after copying

```text
Multi_Tool_Autonomous_AI_Agent/
├── .github/
│   └── workflows/
│       └── tests.yml
├── multi-tool-autonomous-agent/
│   ├── agent.py                 # keep your existing file
│   └── tools.py                 # use the updated file in this package
├── tests/
│   ├── conftest.py
│   ├── test_tools.py
│   ├── test_agent.py
│   ├── test_agent_workflow.py
│   └── test_live_e2e.py
├── pytest.ini
└── requirements.txt             # keep your existing file
```

## Install and run offline tests (PowerShell)

```powershell
python -m pip install -r requirements.txt
python -m pytest -v
```

The normal suite mocks DuckDuckGo and Gemini; it does not need a real API key and does not call the internet.

## Run the real Gemini E2E smoke test (optional)

This makes a real Gemini API request and may consume quota:

```powershell
$env:GOOGLE_API_KEY="YOUR_API_KEY"
$env:RUN_LIVE_E2E="1"
python -m pytest tests/test_live_e2e.py -v
```

To return to the normal test mode:

```powershell
Remove-Item Env:RUN_LIVE_E2E
```

## Important scope note

The offline workflow test uses a deterministic fake agent to validate tool registration, tool invocation, outputs, and source collection together. It is an integration/E2E-style test of the application's workflow, but it does not measure Gemini's autonomous tool-selection quality. The optional live test exercises the real Gemini-backed agent for one simple tool-use task. A single live smoke test cannot guarantee every prompt will lead the model to choose the intended tools.
