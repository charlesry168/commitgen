"""Tests for commitgen formatting and diff handling."""
import sys
import os
import subprocess
from unittest.mock import patch, MagicMock
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import commitgen as cg


SAMPLE_DIFF = """diff --git a/app/auth.py b/app/auth.py
index abc1234..def5678 100644
--- a/app/auth.py
+++ b/app/auth.py
@@ -10,6 +10,12 @@ def login(username, password):
     if not user:
         raise ValueError("User not found")
+    # Check account lockout
+    if user.failed_attempts >= 5:
+        raise ValueError("Account locked")
+    if not verify_password(password, user.hashed_password):
+        user.failed_attempts += 1
+        raise ValueError("Invalid password")
     return create_token(user)"""


def test_truncate_long_diff():
    long_diff = "x" * 20000
    with patch("httpx.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"content": [{"text": "fix: truncate test"}]}
        mock_post.return_value = mock_resp
        os.environ["ANTHROPIC_API_KEY"] = "test-key"
        result = cg.generate_message(long_diff)
        call_args = mock_post.call_args
        body = call_args.kwargs["json"]
        msg_content = body["messages"][0]["content"]
        assert "truncated" in msg_content
        assert result == "fix: truncate test"


def test_generate_message_sends_diff():
    with patch("httpx.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"content": [{"text": "feat(auth): add account lockout"}]}
        mock_post.return_value = mock_resp
        os.environ["ANTHROPIC_API_KEY"] = "test-key"
        result = cg.generate_message(SAMPLE_DIFF)
        assert result == "feat(auth): add account lockout"
        call_args = mock_post.call_args
        assert SAMPLE_DIFF in call_args.kwargs["json"]["messages"][0]["content"]


def test_generate_requires_api_key():
    import pytest
    with patch.dict(os.environ, {}, clear=True):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
            cg.generate_message("diff")


def test_get_staged_diff_empty(tmp_path):
    with patch("subprocess.run") as mock_run:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_run.return_value = mock_result
        diff = cg.get_staged_diff()
        assert diff == ""


def test_get_staged_diff_content(tmp_path):
    with patch("subprocess.run") as mock_run:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = SAMPLE_DIFF
        mock_run.return_value = mock_result
        diff = cg.get_staged_diff()
        assert "auth.py" in diff
