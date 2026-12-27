import os
import shutil
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


class ModelTests(unittest.TestCase):
    def test_environment_precedence(self):
        with TemporaryDirectory() as root:
            package = Path(root) / "agents_planner"
            package.mkdir()
            shutil.copy(
                Path(__file__).parents[1] / "agents_planner/__init__.py", package
            )
            (package / "agent.py").write_text("from . import MODEL")
            (Path(root) / ".env").write_text("GOOGLE_GENAI_MODEL=local")
            for env, expected in [
                ({}, "local"),
                ({"GOOGLE_GENAI_MODEL": "shell"}, "shell"),
            ]:
                with patch.dict(os.environ, env, clear=True), patch.dict(sys.modules):
                    sys.modules.pop("agents_planner", None)
                    sys.modules.pop("agents_planner.agent", None)
                    with patch.object(sys, "path", [root, *sys.path]):
                        from agents_planner import agent

                    self.assertEqual(agent.MODEL, expected)
