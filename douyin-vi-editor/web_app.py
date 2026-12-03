"""Giao dien web cuc bo cho pipeline dich va long tieng video Trung.

Chay trong thu muc douyin-vi-editor:
    python web_app.py
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import socket
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
OUTPUT = ROOT / "output"
INPUT = ROOT / "input"
CONFIG = ROOT / "cau_hinh.json"
PIPELINE = ROOT / "pipeline.py"
PROJECT_RE = re.compile(r"^[A-Za-z0-9_-]{1,48}$")
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.RLock()
BATCHES: dict[str, list[str]] = {}
MAX_BATCH_LINKS = 100
DOUYIN_LINK_RE = re.compile(
    r"(?<![\w.@/-])(?:https?://)?(?:[a-z0-9-]+\.)*(?:douyin|iesdouyin)\.com/"
    r"(?:(?!https?://)[a-z0-9._~!$&*+=:/?%#@-])+",
    re.IGNORECASE,
)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def safe_project(name: str) -> str:
    if not PROJECT_RE.fullmatch(name or ""):
        raise ValueError("Tên dự án chỉ gồm chữ, số, gạch ngang và gạch dưới.")
    return name


def next_project_name() -> str:
    used = {p.name for p in OUTPUT.glob("video_*") if p.is_dir()}
    used.update(p.stem for p in INPUT.glob("video_*.mp4"))
    with JOBS_LOCK:
        used.update(job["project"] for job in JOBS.values())
    index = 1
    while f"video_{index:02d}" in used:
        index += 1
    return f"video_{index:02d}"


def project_paths(name: str) -> dict[str, Path]:
    name = safe_project(name)
    folder = OUTPUT / name
    return {
        "input": INPUT / f"{name}.mp4",
        "clean": folder / "video_clean.mp4",
        "transcript": folder / "srt" / "transcript_zh.srt",
        "translation": folder / "srt" / "sub_viet.srt",
        "preview": folder / "video_sub.mp4",
        "voice": folder / "voice_viet.wav",
        "final": folder / "final" / "video_final.mp4",
        "log": folder / "log.txt",
    }


def project_summary(name: str, include_text: bool = False) -> dict:
    paths = project_paths(name)
    exists = {key: path.exists() for key, path in paths.items()}
    labels = ["Nguồn video", "Làm sạch", "Nhận diện", "Dịch Việt", "Gắn phụ đề", "Giọng Việt", "Hoàn thành"]
    artifact_keys = ["input", "clean", "transcript", "translation", "preview", "voice", "final"]
    states = []
    found_gap = False
    for label, key in zip(labels, artifact_keys):
        if exists[key]:
            state = "done"
        elif not found_gap:
            state = "current"
            found_gap = True
        else:
            state = "waiting"
        states.append({"label": label, "key": key, "state": state})

    with JOBS_LOCK:
        latest_job = next((job.copy() for job in reversed(JOBS.values()) if job["project"] == name), None)
    running = latest_job if latest_job and latest_job["status"] == "running" else None
    if running:
        for item in states:
            if item["state"] == "current":
                item["state"] = "running"
                break

    result = {
        "name": name,
        "exists": exists,
        "steps": states,
        "log_tail": "\n".join(read_text(paths["log"]).splitlines()[-14:]),
        "running_job": running,
        "last_job_status": latest_job["status"] if latest_job else None,
        "media": {
            key: f"/media/{urllib.parse.quote(name)}/{key}"
            for key in ("input", "clean", "preview", "voice", "final")
            if exists[key]
        },
    }
    if include_text:
        result["transcript"] = read_text(paths["transcript"])
        result["translation"] = read_text(paths["translation"])
    return result


def list_projects() -> list[dict]:
    names = set()
    with JOBS_LOCK:
        names.update(job["project"] for job in JOBS.values())
    if OUTPUT.exists():
        names.update(p.name for p in OUTPUT.iterdir() if p.is_dir() and PROJECT_RE.fullmatch(p.name))
    if INPUT.exists():
        names.update(p.stem for p in INPUT.glob("*.mp4") if PROJECT_RE.fullmatch(p.stem))
    return [project_summary(name) for name in sorted(names, reverse=True)]


def run_job(job_id: str, commands: list[list[str]]) -> None:
    output: list[str] = []
    return_code = 0
    try:
        for command in commands:
            output.append("$ " + " ".join(command[1:]))
            process = subprocess.Popen(
                command,
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            assert process.stdout is not None
            for line in process.stdout:
                output.append(line.rstrip())
                with JOBS_LOCK:
                    JOBS[job_id]["output"] = "\n".join(output[-160:])
                    JOBS[job_id]["updated_at"] = time.time()
            return_code = process.wait()
            if return_code:
                break
    except Exception as exc:  # Giu loi trong job de UI hien thi.
        return_code = -1
        output.append(f"Lỗi máy chủ: {exc}")
    with JOBS_LOCK:
        job = JOBS[job_id]
        status = "done" if return_code == 0 else "error"
        if job["action"] == "batch":
            if return_code == 0 and project_paths(job["project"])["transcript"].is_file():
                status = "needs_translation"
                output.append("Đã tạo transcript tiếng Trung. Chờ bản dịch SRT tiếng Việt.")
            elif return_code == 0:
                status = "error"
                output.append("Pipeline kết thúc nhưng chưa tạo transcript tiếng Trung.")
        JOBS[job_id].update(
            status=status,
            return_code=return_code,
            output="\n".join(output[-160:]),
            updated_at=time.time(),
        )


def register_job(project: str, action: str, status: str, **extra) -> dict:
    job_id = uuid.uuid4().hex[:12]
    job = {
        "id": job_id,
        "project": project,
        "action": action,
        "status": status,
        "output": "Đang chờ lượt." if status == "queued" else "Đang chuẩn bị...",
        "return_code": None,
        "updated_at": time.time(),
        **extra,
    }
    JOBS[job_id] = job
    return job


def start_job(project: str, action: str, commands: list[list[str]]) -> dict:
    with JOBS_LOCK:
        if any(job["project"] == project and job["status"] in {"queued", "running"} for job in JOBS.values()):
            raise ValueError("Dự án này đang xử lý hoặc đang chờ trong hàng đợi.")
        job = register_job(project, action, "running")
    threading.Thread(target=run_job, args=(job["id"], commands), daemon=True).start()
    return job.copy()


def pipeline_command(*args: str) -> list[str]:
    return [sys.executable, str(PIPELINE), *args]


def extract_douyin_links(text: str) -> list[str]:
    links: dict[tuple, str] = {}
    for match in DOUYIN_LINK_RE.finditer(text):
        url = match.group().rstrip(".!?")
        parsed = urllib.parse.urlsplit(url if "://" in url else f"https://{url}")
        path = parsed.path.rstrip("/")
        host = parsed.hostname
        if not path or not host:
            continue
        video = re.fullmatch(r"/(?:share/)?(video|note|slides)/(\d{8,})", path)
        modal_id = urllib.parse.parse_qs(parsed.query).get("modal_id", [""])[0]
        if video:
            key = (video[1], video[2])
        elif re.fullmatch(r"\d{8,}", modal_id):
            key = ("video", modal_id)
        else:
            key = (host, path, "" if host == "v.douyin.com" else parsed.query)
        links.setdefault(key, urllib.parse.urlunsplit(("https", host, parsed.path, parsed.query, "")))
    if not links:
        raise ValueError("Không tìm thấy link Douyin trong đoạn văn bản.")
    if len(links) > MAX_BATCH_LINKS:
        raise ValueError(f"Mỗi batch nhận tối đa {MAX_BATCH_LINKS} link khác nhau.")
    return list(links.values())


def batch_snapshot() -> dict | None:
    with JOBS_LOCK:
        batch_id = next(reversed(BATCHES), None)
        if batch_id is None:
            return None
        items = [JOBS[job_id].copy() for job_id in BATCHES[batch_id]]
    return {
        "id": batch_id,
        "active": any(item["status"] in {"queued", "running"} for item in items),
        "items": items,
    }


def run_batch(job_ids: list[str]) -> None:
    for job_id in job_ids:
        with JOBS_LOCK:
            job = JOBS[job_id]
            job.update(status="running", output="Đang chuẩn bị...", updated_at=time.time())
            project, source = job["project"], job["source"]
        run_job(job_id, [
            pipeline_command("buoc", "download", source, "--ten", project),
            pipeline_command("buoc", "clean", project),
            pipeline_command("buoc", "transcribe", project),
        ])


def start_batch(text: str) -> dict:
    sources = extract_douyin_links(text)
    with JOBS_LOCK:
        current = batch_snapshot()
        if current and current["active"]:
            raise ValueError("Một batch đang chạy. Hãy đợi batch đó kết thúc.")
        batch_id = uuid.uuid4().hex[:12]
        job_ids = [
            register_job(next_project_name(), "batch", "queued", source=source)["id"]
            for source in sources
        ]
        BATCHES[batch_id] = job_ids
        snapshot = batch_snapshot()
    threading.Thread(target=run_batch, args=(job_ids,), daemon=True).start()
    return snapshot


class AppHandler(BaseHTTPRequestHandler):
    server_version = "VietDubLocal/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def json_response(self, payload: dict | list, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 2_000_000:
            raise ValueError("Dữ liệu gửi lên quá lớn.")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/projects":
            return self.json_response({"projects": list_projects(), "suggested_name": next_project_name()})
        if parsed.path == "/api/batch":
            return self.json_response({"batch": batch_snapshot()})
        if parsed.path == "/api/project":
            query = urllib.parse.parse_qs(parsed.query)
            try:
                return self.json_response(project_summary(query.get("name", [""])[0], include_text=True))
            except ValueError as exc:
                return self.json_response({"error": str(exc)}, 400)
        if parsed.path.startswith("/api/job/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            return self.json_response(job or {"error": "Không tìm thấy tác vụ."}, 200 if job else 404)
        if parsed.path.startswith("/media/"):
            return self.serve_media(parsed.path)
        return self.serve_static(parsed.path)

    def do_POST(self) -> None:
        try:
            payload = self.read_json()
            if self.path == "/api/action":
                return self.handle_action(payload)
            if self.path == "/api/batch":
                return self.json_response({"batch": start_batch(str(payload.get("text", "")))}, 202)
            if self.path == "/api/subtitle":
                return self.handle_subtitle(payload)
            if self.path == "/api/config":
                return self.handle_config(payload)
            return self.json_response({"error": "Đường dẫn API không tồn tại."}, 404)
        except (ValueError, json.JSONDecodeError) as exc:
            return self.json_response({"error": str(exc)}, 400)
        except Exception as exc:
            return self.json_response({"error": f"Lỗi máy chủ: {exc}"}, 500)

    def handle_action(self, payload: dict) -> None:
        action = str(payload.get("action", ""))
        project = safe_project(str(payload.get("project") or next_project_name()))
        if action == "start":
            source = str(payload.get("source", "")).strip()
            if not source:
                raise ValueError("Hãy dán link Douyin hoặc đường dẫn file MP4.")
            commands = [pipeline_command("run", source, "--mode", "duyet", "--ten", project)]
        elif action == "preview":
            commands = [
                pipeline_command("kiem-dich", project),
                pipeline_command("buoc", "burn", project, "--lam-lai"),
            ]
        elif action == "continue":
            commands = [pipeline_command("tiep", project)]
        elif action == "revoice":
            speed = float(payload.get("speed", 1.0))
            if not 0.75 <= speed <= 1.5:
                raise ValueError("Tốc độ phải nằm trong khoảng 0.75 đến 1.5.")
            commands = [pipeline_command("sua-voice", project, "--toc-do", str(speed))]
        elif action == "offset":
            offset = float(payload.get("offset", 0))
            if not -30 <= offset <= 30:
                raise ValueError("Độ lệch phải nằm trong khoảng -30 đến 30 giây.")
            commands = [pipeline_command("lech", project, str(offset))]
        elif action == "remux":
            commands = [pipeline_command("buoc", "mux", project, "--lam-lai")]
        else:
            raise ValueError("Tác vụ không hợp lệ.")
        self.json_response({"job": start_job(project, action, commands), "project": project}, 202)

    def handle_subtitle(self, payload: dict) -> None:
        project = safe_project(str(payload.get("project", "")))
        content = str(payload.get("content", ""))
        if not content.strip():
            raise ValueError("Nội dung phụ đề đang trống.")
        target = project_paths(project)["translation"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            stamp = time.strftime("%H%M%S")
            shutil.copy2(target, target.with_name(f"sub_viet_truoc_sua_{stamp}.srt"))
        target.write_text(content.replace("\r\n", "\n").strip() + "\n", encoding="utf-8")
        check = subprocess.run(
            pipeline_command("kiem-dich", project),
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        output = (check.stdout + "\n" + check.stderr).strip()
        self.json_response({"ok": check.returncode == 0, "message": output or "Đã lưu phụ đề."})

    def handle_config(self, payload: dict) -> None:
        allowed = {"giong", "toc_do", "tieng_goc", "tieng_goc_khi_long", "giong_viet", "whisper_model"}
        config = json.loads(read_text(CONFIG) or "{}")
        for key, value in payload.items():
            if key in allowed:
                config[key] = value
        CONFIG.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.json_response({"ok": True, "config": config})

    def serve_static(self, url_path: str) -> None:
        relative = "index.html" if url_path in ("", "/") else urllib.parse.unquote(url_path.lstrip("/"))
        candidate = (WEB / relative).resolve()
        if WEB.resolve() not in candidate.parents and candidate != WEB.resolve():
            return self.send_error(HTTPStatus.FORBIDDEN)
        if not candidate.is_file():
            candidate = WEB / "index.html"
        data = candidate.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(candidate.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def serve_media(self, url_path: str) -> None:
        parts = [urllib.parse.unquote(x) for x in url_path.split("/") if x]
        if len(parts) != 3:
            return self.send_error(HTTPStatus.NOT_FOUND)
        _, project, key = parts
        try:
            path = project_paths(project).get(key)
        except ValueError:
            path = None
        if not path or not path.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND)
        size = path.stat().st_size
        start, end = 0, size - 1
        range_header = self.headers.get("Range")
        status = 200
        if range_header and range_header.startswith("bytes="):
            match = re.match(r"bytes=(\d*)-(\d*)", range_header)
            if match:
                start = int(match.group(1) or 0)
                end = min(int(match.group(2) or end), end)
                status = 206
        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Content-Disposition", f'inline; filename="{path.name}"')
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with path.open("rb") as handle:
            handle.seek(start)
            remaining = length
            while remaining:
                chunk = handle.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)


def main() -> None:
    parser = argparse.ArgumentParser(description="Web UI cho pipeline dịch và lồng tiếng")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), AppHandler, bind_and_activate=False)
    try:
        if os.name == "nt":
            server.allow_reuse_address = False
            server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        server.server_bind()
        server.server_activate()
    except OSError as exc:
        server.server_close()
        parser.exit(1, f"Could not listen on {args.host}:{args.port}: {exc}\n")
    print(f"Open http://{args.host}:{args.port}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
