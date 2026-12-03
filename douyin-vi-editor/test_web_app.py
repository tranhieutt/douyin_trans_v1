import json
import threading
import unittest
import urllib.request
from unittest.mock import patch

import web_app


class BatchTest(unittest.TestCase):
    def test_extract_from_share_text_preserves_order_and_deduplicates(self):
        text = (
            "Mở Douyin：https://v.douyin.com/Abc/?from=share，"
            "https://example.org/ignore; www.douyin.com/video/123456789.\n"
            "https://v.douyin.com/Abc/ https://www.iesdouyin.com/share/video/123456789/"
        )
        self.assertEqual(web_app.extract_douyin_links(text), [
            "https://v.douyin.com/Abc/?from=share",
            "https://www.douyin.com/video/123456789",
        ])
        with self.assertRaises(ValueError):
            web_app.extract_douyin_links("https://example.org/ https://notdouyin.com/video/123456789")

    def test_batch_runs_in_order_and_continues_after_error(self):
        with (
            patch.object(web_app, "JOBS", {}),
            patch.object(web_app, "BATCHES", {}),
            patch.object(web_app.threading, "Thread") as worker,
            patch.object(web_app.subprocess, "Popen") as start_process,
            patch.object(web_app.Path, "is_file", return_value=True),
        ):
            start_process.return_value.stdout = []
            start_process.return_value.wait.side_effect = [1, 0, 0, 0]
            batch = web_app.start_batch("https://v.douyin.com/first/ https://v.douyin.com/second/")
            first, second = batch["items"]
            self.assertNotEqual(first["project"], second["project"])
            with self.assertRaises(ValueError):
                web_app.start_batch("https://v.douyin.com/third/")
            web_app.run_batch(worker.call_args.kwargs["args"][0])
            commands = [call.args[0][3:] for call in start_process.call_args_list]
            self.assertEqual(commands, [
                ["download", first["source"], "--ten", first["project"]],
                ["download", second["source"], "--ten", second["project"]],
                ["clean", second["project"]],
                ["transcribe", second["project"]],
            ])
            result = web_app.batch_snapshot()
            self.assertFalse(result["active"])
            self.assertEqual([item["status"] for item in result["items"]], ["error", "needs_translation"])


class WebAppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = web_app.ThreadingHTTPServer(("127.0.0.1", 0), web_app.AppHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get_json(self, path):
        with urllib.request.urlopen(self.base_url + path, timeout=5) as response:
            self.assertEqual(response.status, 200)
            return json.load(response)

    def test_index_and_projects(self):
        with urllib.request.urlopen(self.base_url, timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"B\xc3\xa0n d\xe1\xbb\xb1ng", response.read())
        payload = self.get_json("/api/projects")
        self.assertIn("projects", payload)
        self.assertIn("suggested_name", payload)

    def test_existing_project_and_media_range(self):
        projects = self.get_json("/api/projects")["projects"]
        if not projects:
            self.skipTest("Không có dự án mẫu trong input/output")
        project = projects[0]
        detail = self.get_json(f"/api/project?name={project['name']}")
        self.assertEqual(len(detail["steps"]), 7)
        media_key = next((key for key in ("final", "preview", "clean", "input") if key in detail["media"]), None)
        if not media_key:
            self.skipTest("Dự án mẫu chưa có media")
        request = urllib.request.Request(
            self.base_url + detail["media"][media_key],
            headers={"Range": "bytes=0-1023"},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 206)
            self.assertTrue(response.headers["Content-Range"].startswith("bytes 0-"))
            self.assertLessEqual(len(response.read()), 1024)


if __name__ == "__main__":
    unittest.main()
