import json
import tempfile
import unittest
from pathlib import Path

from kdenlive_mcp.server import TOOLS, handle_rpc_request


class TestKdenliveMCP(unittest.TestCase):
    def test_initialize_and_tools_list(self):
        init = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["name"], "kdenlive-mcp")
        tl = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(TOOLS), 8)
        self.assertIn("kdenlive_timeline", [t["name"] for t in tl["result"]["tools"]])

    def test_create_inspect_add_clip_and_timeline(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            proj = str(Path(tmp_dir) / "demo.kdenlive")
            r1 = handle_rpc_request({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "kdenlive_project", "arguments": {"action": "create", "params": {"out_path": proj, "profile": "1080p24"}}}})
            self.assertEqual(json.loads(r1["result"]["content"][0]["text"])["status"], "created")

            r2 = handle_rpc_request({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "kdenlive_media", "arguments": {"action": "add_color", "params": {"project_path": proj, "color_hex": "#102030"}}}})
            pid = json.loads(r2["result"]["content"][0]["text"])["producer_id"]

            r3 = handle_rpc_request({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "kdenlive_timeline", "arguments": {"action": "insert_clip", "params": {"project_path": proj, "track_id": "track_v1", "producer_id": pid}}}})
            self.assertEqual(json.loads(r3["result"]["content"][0]["text"])["status"], "inserted")

            r4 = handle_rpc_request({"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "kdenlive_effect", "arguments": {"action": "add_filter", "params": {"project_path": proj, "target_id": pid, "mlt_service": "brightness", "params": {"level": 1.1}}}}})
            self.assertEqual(json.loads(r4["result"]["content"][0]["text"])["status"], "added")

            r5 = handle_rpc_request({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "kdenlive_project", "arguments": {"action": "inspect", "params": {"project_path": proj}}}})
            info = json.loads(r5["result"]["content"][0]["text"])
            self.assertEqual(len(info["producers"]), 1)
            self.assertEqual(info["tracks"][0]["entry_count"], 1)

    def test_prompts_resources_and_allowed_roots(self):
        import os

        pl = handle_rpc_request({"jsonrpc": "2.0", "id": 8, "method": "prompts/list"})
        self.assertGreaterEqual(len(pl["result"]["prompts"]), 2)
        pg = handle_rpc_request({"jsonrpc": "2.0", "id": 9, "method": "prompts/get", "params": {"name": "create_youtube_short", "arguments": {"project_path": "a.kdenlive", "clip_path": "b.mp4"}}})
        self.assertIn("shorts_1080x1920", pg["result"]["messages"][0]["content"]["text"])

        rl = handle_rpc_request({"jsonrpc": "2.0", "id": 10, "method": "resources/list"})
        self.assertEqual(rl["result"]["resources"][0]["uri"], "kdenlive://profiles")
        rr = handle_rpc_request({"jsonrpc": "2.0", "id": 11, "method": "resources/read", "params": {"uri": "kdenlive://profiles"}})
        self.assertIn("1080p24", rr["result"]["contents"][0]["text"])

        old = os.environ.get("KDENLIVE_MCP_ALLOWED_ROOTS")
        try:
            os.environ["KDENLIVE_MCP_ALLOWED_ROOTS"] = "/tmp/kdenlive_allowed_only"
            blocked = handle_rpc_request({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "kdenlive_project", "arguments": {"action": "create", "params": {"out_path": "/etc/evil.kdenlive"}}}})
            self.assertIn("error", blocked)
        finally:
            if old is None:
                os.environ.pop("KDENLIVE_MCP_ALLOWED_ROOTS", None)
            else:
                os.environ["KDENLIVE_MCP_ALLOWED_ROOTS"] = old


if __name__ == "__main__":
    unittest.main()
