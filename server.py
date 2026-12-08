#!/usr/bin/env python3
"""
REST API & Web Agent Backend Server
Serves the web dashboard, manages SQLite media & posting records,
and executes 1-click automated posting to Facebook, Kijiji, and Zumper.
"""

import http.server
import socketserver
import json
import io
import zipfile
import os
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from data.database import (
    get_all_units,
    get_unit_by_id,
    add_media_asset,
    update_posting_status,
    update_unit_master_content,
    init_db,
    seed_from_sample_if_empty,
    get_all_applicants,
    upsert_applicant,
    get_ad_analytics,
    upsert_ad_analytics
)
from modules.automated_poster import AutomatedPoster
from modules.content_generator import package_all_listings_for_unit
from modules.tenant_screening import analyze_tenant_application, generate_gmail_compose_url
from modules.lifecycle_manager import (
    get_lifecycle_overview,
    toggle_posting_active,
    delete_unit_posting,
    execute_7day_refresh,
    check_and_run_all_due_refreshes
)

PORT = int(os.environ.get("PORT", 8000))
DOCS_DIR = Path(__file__).parent / "docs"
MEDIA_DIR = Path(__file__).parent / "media"
REPORTS_DIR = Path(__file__).parent / "reports"

class AgentAPIHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DOCS_DIR), **kwargs)

    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, PUT, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/units":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            units = get_all_units()
            self.wfile.write(json.dumps({"success": True, "properties": units}).encode("utf-8"))
            return

        elif path == "/api/applicants":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            applicants = get_all_applicants()
            self.wfile.write(json.dumps({"success": True, "applicants": applicants}).encode("utf-8"))
            return

        elif path == "/api/lifecycle":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            overview = get_lifecycle_overview()
            self.wfile.write(json.dumps({"success": True, "lifecycle": overview}).encode("utf-8"))
            return

        elif path == "/api/analytics":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            analytics = get_ad_analytics()
            self.wfile.write(json.dumps({"success": True, "analytics": analytics}).encode("utf-8"))
            return

        elif path.startswith("/api/units/") and path.endswith("/package"):
            # e.g. /api/units/unit_1/package
            unit_id = path.split("/")[3]
            unit = get_unit_by_id(unit_id)
            if not unit:
                self.send_error(404, "Unit not found")
                return
            pkg = package_all_listings_for_unit(unit)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "package": pkg}).encode("utf-8"))
            return

        elif path.startswith("/api/units/") and path.endswith("/photos.zip"):
            # Ready-to-upload numbered photo pack (.zip) combining building exterior + suite photos
            unit_id = path.split("/")[3]
            unit = get_unit_by_id(unit_id)
            if not unit:
                self.send_error(404, "Unit not found")
                return
            poster = AutomatedPoster(unit_id=unit_id, platform="facebook")
            photo_paths = poster._get_or_download_unit_photos()
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for p_str in photo_paths:
                    p = Path(p_str)
                    if p.exists() and p.is_file():
                        zf.write(p, arcname=p.name)
            zip_bytes = buf.getvalue()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{unit_id}_315_kent_photos.zip"')
            self.send_header("Content-Length", str(len(zip_bytes)))
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(zip_bytes)
            return

        # Serve static media files if requested
        elif path.startswith("/media/"):
            rel_path = path[len("/media/"):]
            file_path = MEDIA_DIR / rel_path
            if file_path.exists() and file_path.is_file():
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self._set_cors_headers()
                self.end_headers()
                with open(file_path, "rb") as f:
                    self.wfile.write(f.read())
                return

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8")
        data = json.loads(body) if body else {}

        # 1-Click Automated Poster Endpoint
        if path == "/api/post-unit":
            unit_id = data.get("unit_id")
            platform = data.get("platform")
            headless = data.get("headless", False)
            auto_publish = data.get("auto_publish", False)

            if not unit_id or not platform:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id and platform required"}).encode("utf-8"))
                return

            print(f"\n[API 1-Click Trigger] Running automated poster for {unit_id} -> {platform} (auto_publish={auto_publish})...")
            try:
                poster = AutomatedPoster(unit_id=unit_id, platform=platform, headless=headless, auto_publish=auto_publish)
                result = poster.run()
            except Exception as e:
                print(f"[API Poster Exception] {e}")
                result = {"success": False, "error": str(e)}

            self.send_response(200 if result.get("success", False) else 500)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # Add Media to Unit Endpoint
        elif path == "/api/media":
            unit_id = data.get("unit_id")
            media_type = data.get("media_type", "photo")
            web_url = data.get("web_url")
            file_path = data.get("file_path")
            caption = data.get("caption", "")
            is_cover = data.get("is_cover", False)

            if not unit_id or (not web_url and not file_path):
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id and web_url or file_path required"}).encode("utf-8"))
                return

            add_media_asset(unit_id, media_type, file_path=file_path, web_url=web_url, caption=caption, is_cover=is_cover)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "message": "Media asset added to database"}).encode("utf-8"))
            return

        # Save or Update Applicant Endpoint
        elif path == "/api/applicants":
            saved = upsert_applicant(data)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "applicant": saved}).encode("utf-8"))
            return

        # AI Credit & Income Analysis Endpoint
        elif path == "/api/analyze-credit":
            unit_id = data.get("unit_id", "unit_3")
            unit = get_unit_by_id(unit_id) or {"name": "315 Kent St", "financials": {"target_rent": 2075}}
            analysis = analyze_tenant_application(data, unit)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "analysis": analysis}).encode("utf-8"))
            return

        # 7-Day Auto-Refresh Lifecycle: Toggle Active / Inactive
        elif path == "/api/postings/toggle-active":
            unit_id = data.get("unit_id")
            is_active = data.get("is_active", True)
            if not unit_id:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id required"}).encode("utf-8"))
                return
            result = toggle_posting_active(unit_id, is_active)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # 1-Click Delete / Take Down Posting Endpoint
        elif path in ("/api/delete-posting", "/api/postings/delete"):
            unit_id = data.get("unit_id")
            platform = data.get("platform", "all")
            run_bot = data.get("run_bot", False)
            headless = data.get("headless", False)
            if not unit_id:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id required"}).encode("utf-8"))
                return
            result = delete_unit_posting(unit_id=unit_id, platform=platform, run_bot=run_bot, headless=headless)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # Mark Posting as Posted (Assisted Posting Assistant Mode)
        elif path == "/api/postings/mark-posted":
            unit_id = data.get("unit_id")
            platform = data.get("platform")
            external_url = data.get("external_url")
            if not unit_id or not platform:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id and platform required"}).encode("utf-8"))
                return
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            update_posting_status(unit_id, platform, "posted", external_url=external_url, log=f"Manual Assisted Post on {now_str}")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "status": "posted"}).encode("utf-8"))
            return

        # 7-Day Auto-Refresh Lifecycle: Take Down & Re-Post Fresh Now
        elif path == "/api/postings/refresh":
            unit_id = data.get("unit_id")
            platform = data.get("platform", "all")
            run_bot = data.get("run_bot", False)
            headless = data.get("headless", False)
            if not unit_id:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id required"}).encode("utf-8"))
                return
            result = execute_7day_refresh(unit_id=unit_id, platform=platform, run_bot=run_bot, headless=headless)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # Master Ad Content Sync: Update Master fields across all channels
        elif path == "/api/units/master-content":
            unit_id = data.get("unit_id")
            if not unit_id:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": "unit_id required"}).encode("utf-8"))
                return
            update_unit_master_content(
                unit_id=unit_id,
                title=data.get("title"),
                price=data.get("price"),
                avail_date=data.get("avail_date"),
                description=data.get("description"),
                video_url=data.get("video_url")
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "message": f"Master ad content synchronized for {unit_id}"}).encode("utf-8"))
            return

        # Ad Analytics Logging: Update views, inquiries, applications
        elif path == "/api/analytics":
            updated = upsert_ad_analytics(data)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "analytics": updated}).encode("utf-8"))
            return

        self.send_error(404, "Endpoint not found")

def run_server():
    init_db()
    seed_from_sample_if_empty()
    os.chdir(Path(__file__).parent)
    with http.server.ThreadingHTTPServer(("", PORT), AgentAPIHandler) as httpd:
        print(f"\n[Durham Rental Agent Server] Live on http://localhost:{PORT}")
        print(" • Serving dashboard from /docs")
        print(" • REST API & 1-Click Posting Engine active (Multi-threaded)")
        print("Press Ctrl+C to terminate.\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")

if __name__ == "__main__":
    run_server()
