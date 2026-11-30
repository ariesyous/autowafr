"""Exercise the provider SDKs on the sample transcript using local HTTP responses."""

import io
import json
import os
import socket
import sys
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from llm_inference import DEFAULT_MODELS
from war_orchestrator import WARAutomation, _create_llm_client


class ProviderEndpoint(BaseHTTPRequestHandler):
    def do_POST(self):
        path = unquote(self.path)
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append((path, body))
        answer = json.dumps({"answer": "insufficient_info", "notes": "Offline fixture"})

        if path.endswith("/messages"):
            response = {
                "type": "message", "id": "msg_fixture", "role": "assistant",
                "model": body["model"], "stop_reason": "end_turn", "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 10},
                "content": [
                    {"type": "thinking", "thinking": "Fixture", "signature": "fixture"},
                    {"type": "text", "text": answer},
                ],
            }
        else:
            if "/model/" in path:
                answer = "<reasoning>Fixture</reasoning>" + answer
            response = {
                "object": "chat.completion", "id": "cmpl_fixture", "created": 1,
                "model": body.get("model", DEFAULT_MODELS["bedrock"]),
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": answer}}],
            }

        data = json.dumps(response).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class ProviderDefaultsTest(unittest.TestCase):
    def test_sample_review_through_each_sdk(self):
        server = HTTPServer(("127.0.0.1", 0), ProviderEndpoint)
        server.requests = []
        self.addCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_port}"
        env = {
            key: value for key, value in os.environ.items()
            if not key.startswith(("ANTHROPIC_", "OPENAI_", "GROQ_", "AWS_"))
        }
        env.update({
            "ANTHROPIC_API_KEY": "fixture", "ANTHROPIC_BASE_URL": base,
            "OPENAI_API_KEY": "fixture", "OPENAI_BASE_URL": base + "/v1",
            "GROQ_API_KEY": "fixture", "GROQ_BASE_URL": base,
            "AWS_ACCESS_KEY_ID": "fixture", "AWS_SECRET_ACCESS_KEY": "fixture",
            "AWS_ENDPOINT_URL_BEDROCK_RUNTIME": base, "AWS_EC2_METADATA_DISABLED": "true",
            "AWS_CONFIG_FILE": os.devnull, "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
            "NO_PROXY": "127.0.0.1",
        })
        real_lookup = socket.getaddrinfo

        def local_lookup(host, *args, **kwargs):
            self.assertIn(host, ("127.0.0.1", b"127.0.0.1"))
            return real_lookup(host, *args, **kwargs)

        expected_options = {
            "anthropic": {"max_tokens": 2000, "thinking": {"type": "between_tools"}},
            "openai": {"max_completion_tokens": 2000, "reasoning_effort": "none"},
            "groq": {"max_completion_tokens": 8192, "reasoning_effort": "high"},
            "bedrock": {"max_completion_tokens": 2000},
        }
        with (
            TemporaryDirectory() as tmp,
            patch.dict(os.environ, env, clear=True),
            patch.object(socket, "getaddrinfo", local_lookup),
            redirect_stdout(io.StringIO()),
        ):
            runner = WARAutomation(output_dir=tmp)
            transcript = runner.process_transcripts([ROOT / "transcripts/sample_wafr_discussion.txt"])
            coverage = runner.check_coverage(transcript)
            for provider, options in expected_options.items():
                with self.subTest(provider=provider):
                    server.requests.clear()
                    client = _create_llm_client(provider, region="us-east-1")
                    review = runner.run_analysis(transcript, coverage, client.infer)
                    answers = [a for pillar in review.pillar_analyses for a in pillar.answers]
                    self.assertTrue(answers)
                    self.assertEqual(len(server.requests), len(answers))
                    self.assertTrue(all(a.notes == "Offline fixture" for a in answers))
                    for path, body in server.requests:
                        if provider == "bedrock":
                            self.assertEqual(path, f"/model/{DEFAULT_MODELS[provider]}/invoke")
                        else:
                            self.assertEqual(body["model"], DEFAULT_MODELS[provider])
                        for key, value in options.items():
                            self.assertEqual(body[key], value)
                        if provider in ("anthropic", "openai"):
                            self.assertNotIn("temperature", body)
                        if provider != "anthropic":
                            self.assertNotIn("max_tokens", body)
