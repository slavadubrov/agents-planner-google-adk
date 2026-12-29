"""The command from the README with a local server in place of the Gemini API."""

import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[1] / "agents_planner"
ANSWERS = {
    "Task Analysis AI": "the subtasks",
    "Agent Design AI": "the agents",
    "Workflow Design AI": "the workflow",
    "Documentation AI": "The plan is saved.",
}
# ADK refuses local addresses, so load_web_page sends nothing.
READ_PAGE = {"name": "load_web_page", "args": {"url": "http://localhost/"}}
TOOL_CALLS = {
    "Agent Design AI": READ_PAGE,
    "Workflow Design AI": READ_PAGE,
    "Documentation AI": {"name": "save_plan", "args": {"content": "# Plan"}},
}


@pytest.fixture
def gemini():
    """Answers like the Gemini API and records (path, role, prompt, contents)."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            prompt = body["systemInstruction"]["parts"][0]["text"]
            role = next(role for role in ANSWERS if role in prompt)
            requests.append((self.path, role, prompt, body["contents"]))

            part = {"text": ANSWERS[role]}
            if role in TOOL_CALLS and len(body["contents"]) == 1:
                part = {"functionCall": TOOL_CALLS[role]}
            content = {"role": "model", "parts": [part]}
            answer = {"candidates": [{"content": content, "finishReason": "STOP"}]}
            data = json.dumps(answer).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=[0.01], daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", requests
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize(
    ("setting", "model"),
    [
        ("", "gemini-3.8-flash"),
        ("GOOGLE_GENAI_MODEL=gemini-from-env-file", "gemini-from-env-file"),
    ],
)
def test_adk_run_writes_the_plan(gemini, tmp_path, setting, model):
    url, requests = gemini
    shutil.copytree(PACKAGE, tmp_path / PACKAGE.name)
    (tmp_path / ".env").write_text(
        f"GOOGLE_API_KEY=not-a-key\nGOOGLE_GEMINI_BASE_URL={url}\n{setting}\n"
    )
    plan = tmp_path / "docs/agent_system_description.md"
    plan.parent.mkdir()
    plan.write_text("an older plan")

    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("GOOGLE", "GEMINI"))
    }
    command = [
        sys.executable,
        "-m",
        "google.adk.cli",
        "run",
        PACKAGE.name,
        "Sort emails",
    ]
    run = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True)

    assert run.returncode == 0, run.stderr
    assert plan.read_text() == "# Plan"
    assert {path for path, *_ in requests} == {
        f"/v1beta/models/{model}:generateContent"
    }

    # The first agent reads the request. Each later agent gets the documents that its
    # prompt names, and the last one gets all three.
    prompts = {role: prompt for _, role, prompt, _ in requests}
    documents = ["the subtasks", "the agents", "the workflow"]
    received = {
        role: [d for d in documents if f"\n{d}\n" in p] for role, p in prompts.items()
    }
    assert received == {
        "Task Analysis AI": [],
        "Agent Design AI": ["the subtasks"],
        "Workflow Design AI": ["the agents"],
        "Documentation AI": documents,
    }
    readers = {
        role for _, role, _, contents in requests if "Sort emails" in str(contents)
    }
    assert readers == {"Task Analysis AI"}

    # Gemini refuses requests that end with an answer of the model.
    assert all(contents[-1]["role"] == "user" for *_, contents in requests)
