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


if __name__ == "__main__":
    unittest.main()
