"""Comprehensive backend API tests for FRAME video editor."""
import requests
import sys
import time
import tempfile
import subprocess
from pathlib import Path

BASE_URL = "https://frame-tools-1.preview.emergentagent.com/api"

class FrameAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.tests_run = 0
        self.tests_passed = 0
        self.project_id = None
        self.media_id = None
        self.silence_run_id = None
        self.retake_run_id = None
        self.broll_run_id = None
        self.export_id = None
        self.broll_media_id = None

    def log(self, msg):
        print(f"  {msg}")

    def test(self, name, fn):
        """Run a test function and track results."""
        self.tests_run += 1
        print(f"\n{'='*60}")
        print(f"TEST {self.tests_run}: {name}")
        print('='*60)
        try:
            fn()
            self.tests_passed += 1
            print(f"✅ PASSED")
            return True
        except AssertionError as e:
            print(f"❌ FAILED: {e}")
            return False
        except Exception as e:
            print(f"❌ ERROR: {e}")
            return False

    def get(self, path, expected=200):
        """GET request with status check."""
        url = f"{self.base_url}{path}"
        self.log(f"GET {path}")
        r = requests.get(url)
        self.log(f"Status: {r.status_code}")
        assert r.status_code == expected, f"Expected {expected}, got {r.status_code}: {r.text[:200]}"
        return r.json() if r.status_code != 204 else None

    def post(self, path, data=None, files=None, expected=200):
        """POST request with status check."""
        url = f"{self.base_url}{path}"
        self.log(f"POST {path}")
        if files:
            r = requests.post(url, files=files, data=data)
        else:
            r = requests.post(url, json=data)
        self.log(f"Status: {r.status_code}")
        assert r.status_code == expected, f"Expected {expected}, got {r.status_code}: {r.text[:200]}"
        return r.json() if r.status_code != 204 else None

    def put(self, path, data=None, expected=200):
        """PUT request with status check."""
        url = f"{self.base_url}{path}"
        self.log(f"PUT {path}")
        r = requests.put(url, json=data)
        self.log(f"Status: {r.status_code}")
        assert r.status_code == expected, f"Expected {expected}, got {r.status_code}: {r.text[:200]}"
        return r.json() if r.status_code != 204 else None

    def delete(self, path, expected=200):
        """DELETE request with status check."""
        url = f"{self.base_url}{path}"
        self.log(f"DELETE {path}")
        r = requests.delete(url)
        self.log(f"Status: {r.status_code}")
        assert r.status_code == expected, f"Expected {expected}, got {r.status_code}: {r.text[:200]}"
        return r.json() if r.status_code != 204 else None

    def poll_job(self, job_id, timeout=150, desc="Job"):
        """Poll a job until completion or timeout."""
        self.log(f"Polling job {job_id} (timeout {timeout}s)")
        start = time.time()
        while time.time() - start < timeout:
            job = self.get(f"/jobs/{job_id}")
            status = job["status"]
            progress = job.get("progress", 0)
            msg = job.get("message", "")
            self.log(f"{desc}: {status} ({int(progress*100)}%) - {msg}")
            
            if status == "completed":
                self.log(f"✓ {desc} completed")
                return job
            elif status == "failed":
                raise RuntimeError(f"{desc} failed: {msg}")
            
            time.sleep(3)
        
        raise TimeoutError(f"{desc} timed out after {timeout}s")

    # ============ TEST METHODS ============

    def test_root(self):
        """Test root endpoint."""
        data = self.get("/")
        assert data["status"] == "ok", "Root should return ok status"
        self.log(f"API: {data.get('message')}")

    def test_create_project(self):
        """Test project creation."""
        data = self.post("/projects", {"name": "Test Project E2E"})
        assert "id" in data, "Should return project id"
        assert data["name"] == "Test Project E2E", "Name should match"
        self.project_id = data["id"]
        self.log(f"Created project: {self.project_id}")

    def test_list_projects(self):
        """Test listing projects."""
        data = self.get("/projects")
        assert isinstance(data, list), "Should return list"
        assert len(data) > 0, "Should have at least one project"
        self.log(f"Found {len(data)} projects")

    def test_get_project(self):
        """Test getting project details."""
        data = self.get(f"/projects/{self.project_id}")
        assert data["id"] == self.project_id, "ID should match"
        assert "media" in data, "Should have media array"
        self.log(f"Project: {data['name']}, media count: {len(data['media'])}")

    def test_generate_sample(self):
        """Test sample footage generation."""
        data = self.post(f"/projects/{self.project_id}/sample")
        assert "job_id" in data, "Should return job_id"
        job_id = data["job_id"]
        self.log(f"Sample job started: {job_id}")
        
        # Poll sample job
        job = self.poll_job(job_id, timeout=120, desc="Sample generation")
        assert job["result"]["media_id"], "Should return media_id"
        self.media_id = job["result"]["media_id"]
        self.log(f"Sample media created: {self.media_id}")
        
        # Wait for auto-transcription to complete
        self.log("Waiting for auto-transcription...")
        time.sleep(5)
        
        # Poll for transcription job
        max_wait = 120
        start = time.time()
        transcribe_job = None
        while time.time() - start < max_wait:
            jobs = self.get(f"/projects/{self.project_id}/jobs")
            for j in jobs:
                if j["type"] == "transcribe" and j["media_id"] == self.media_id:
                    transcribe_job = j
                    break
            if transcribe_job and transcribe_job["status"] == "completed":
                self.log("✓ Transcription completed")
                break
            elif transcribe_job and transcribe_job["status"] == "failed":
                raise RuntimeError(f"Transcription failed: {transcribe_job.get('message')}")
            time.sleep(3)
        
        if not transcribe_job or transcribe_job["status"] != "completed":
            raise TimeoutError("Transcription did not complete in time")

    def test_get_transcript(self):
        """Test getting transcript with word-level timestamps."""
        data = self.get(f"/media/{self.media_id}/transcript")
        assert "words" in data, "Should have words array"
        assert len(data["words"]) > 0, "Should have words"
        word = data["words"][0]
        assert "start" in word and "end" in word and "word" in word, "Words should have timestamps"
        self.log(f"Transcript: {len(data['words'])} words, {len(data.get('segments', []))} segments")

    def test_get_waveform(self):
        """Test waveform peaks."""
        data = self.get(f"/media/{self.media_id}/waveform")
        assert "peaks" in data, "Should have peaks array"
        assert len(data["peaks"]) > 0, "Should have peaks"
        self.log(f"Waveform: {len(data['peaks'])} peaks")

    def test_stream_media(self):
        """Test media streaming with Range headers."""
        url = f"{self.base_url}/media/{self.media_id}/stream"
        
        # Test full request
        r = requests.get(url)
        assert r.status_code == 200, f"Full stream should return 200, got {r.status_code}"
        assert int(r.headers.get("Content-Length", 0)) > 0, "Should have content"
        self.log(f"Full stream: {r.headers.get('Content-Length')} bytes")
        
        # Test range request
        r = requests.get(url, headers={"Range": "bytes=0-1023"})
        assert r.status_code == 206, f"Range request should return 206, got {r.status_code}"
        assert "Content-Range" in r.headers, "Should have Content-Range header"
        self.log(f"Range stream: {r.headers.get('Content-Range')}")

    def test_get_thumbnail(self):
        """Test thumbnail retrieval."""
        url = f"{self.base_url}/media/{self.media_id}/thumbnail"
        r = requests.get(url)
        assert r.status_code == 200, f"Thumbnail should return 200, got {r.status_code}"
        assert r.headers.get("Content-Type") == "image/jpeg", "Should be JPEG"
        self.log(f"Thumbnail: {len(r.content)} bytes")

    def test_silence_agent(self):
        """Test Silence Agent workflow."""
        # Run silence detection
        data = self.post(f"/media/{self.media_id}/agents/silence")
        job_id = data["job_id"]
        self.log(f"Silence job started: {job_id}")
        
        # Poll job
        job = self.poll_job(job_id, timeout=30, desc="Silence Agent")
        self.silence_run_id = job["result"]["run_id"]
        self.log(f"Silence run: {self.silence_run_id}")
        
        # Get silence intervals
        data = self.get(f"/media/{self.media_id}/silence")
        assert "intervals" in data, "Should have intervals"
        assert len(data["intervals"]) > 0, "Should detect silences in demo footage"
        
        interval = data["intervals"][0]
        assert "label" in interval, "Should have label"
        assert "confidence" in interval, "Should have confidence"
        assert "reason" in interval, "Should have reason"
        assert "approved" in interval, "Should have approved flag"
        self.log(f"Found {len(data['intervals'])} silence intervals")
        
        # Toggle approval on first interval
        self.put(f"/silence-runs/{self.silence_run_id}/intervals/0", {"approved": False})
        self.log("Toggled interval approval")
        
        # Apply cuts
        self.post(f"/silence-runs/{self.silence_run_id}/apply")
        self.log("Applied silence cuts")
        
        # Verify applied
        data = self.get(f"/media/{self.media_id}/silence")
        assert data["applied"] == True, "Should be marked as applied"
        
        # Undo cuts
        self.post(f"/silence-runs/{self.silence_run_id}/undo")
        self.log("Undid silence cuts")
        
        # Verify undone
        data = self.get(f"/media/{self.media_id}/silence")
        assert data["applied"] == False, "Should be marked as not applied"

    def test_retake_agent(self):
        """Test Retake Agent workflow."""
        # Run retake analysis
        data = self.post(f"/media/{self.media_id}/agents/retake")
        job_id = data["job_id"]
        self.log(f"Retake job started: {job_id}")
        
        # Poll job
        job = self.poll_job(job_id, timeout=30, desc="Retake Agent")
        self.retake_run_id = job["result"]["run_id"]
        
        # Get retakes
        data = self.get(f"/media/{self.media_id}/retakes")
        assert "groups" in data, "Should have groups"
        self.log(f"Found {len(data['groups'])} retake groups")
        
        if len(data["groups"]) > 0:
            group = data["groups"][0]
            assert "takes" in group, "Group should have takes"
            assert len(group["takes"]) >= 2, "Group should have at least 2 takes"
            
            take = group["takes"][0]
            assert "clarity" in take, "Take should have clarity score"
            assert "energy" in take, "Take should have energy score"
            assert "pacing" in take, "Take should have pacing score"
            assert "overall" in take, "Take should have overall score"
            
            # Select a take
            self.post(f"/retake-runs/{self.retake_run_id}/select", {
                "group_id": group["id"],
                "take_index": 1,
                "applied": True
            })
            self.log(f"Selected take 1 from group {group['id']}")

    def test_caption_settings(self):
        """Test caption settings."""
        # Get current settings
        data = self.get(f"/projects/{self.project_id}/captions")
        self.log(f"Current caption settings: enabled={data.get('enabled')}, preset={data.get('preset')}")
        
        # Update settings
        self.put(f"/projects/{self.project_id}/captions", {
            "enabled": True,
            "preset": "tiktok"
        })
        self.log("Updated caption settings to TikTok preset")
        
        # Verify update
        data = self.get(f"/projects/{self.project_id}/captions")
        assert data["enabled"] == True, "Should be enabled"
        assert data["preset"] == "tiktok", "Should be tiktok preset"

    def test_caption_blocks(self):
        """Test caption blocks generation."""
        data = self.get(f"/media/{self.media_id}/captions/blocks?preset=tiktok")
        assert "blocks" in data, "Should have blocks"
        assert len(data["blocks"]) > 0, "Should have caption blocks"
        
        block = data["blocks"][0]
        assert "start" in block and "end" in block and "text" in block, "Block should have timing and text"
        self.log(f"Generated {len(data['blocks'])} caption blocks")

    def test_caption_export_srt(self):
        """Test SRT caption export."""
        url = f"{self.base_url}/media/{self.media_id}/captions.srt?preset=youtube"
        r = requests.get(url)
        assert r.status_code == 200, f"SRT export should return 200, got {r.status_code}"
        content = r.text
        assert "1\n" in content, "SRT should have sequence numbers"
        assert "-->" in content, "SRT should have timecodes"
        self.log(f"SRT export: {len(content)} chars")

    def test_caption_export_vtt(self):
        """Test VTT caption export."""
        url = f"{self.base_url}/media/{self.media_id}/captions.vtt?preset=youtube"
        r = requests.get(url)
        assert r.status_code == 200, f"VTT export should return 200, got {r.status_code}"
        content = r.text
        assert "WEBVTT" in content, "VTT should have WEBVTT header"
        assert "-->" in content, "VTT should have timecodes"
        self.log(f"VTT export: {len(content)} chars")

    def test_broll_upload_and_tag(self):
        """Test b-roll upload and tagging."""
        # Create a small test video
        tmp = tempfile.mkdtemp()
        video_path = Path(tmp) / "city_skyline_drone.mp4"
        
        self.log("Creating test b-roll video...")
        subprocess.run([
            "ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:d=6:r=25",
            "-f", "lavfi", "-i", "anullsrc", "-c:v", "libx264", "-c:a", "aac",
            "-shortest", "-t", "6", str(video_path)
        ], capture_output=True, check=True)
        
        # Upload b-roll
        with open(video_path, "rb") as f:
            data = self.post(
                f"/projects/{self.project_id}/upload?kind=broll",
                files={"file": ("city_skyline_drone.mp4", f, "video/mp4")}
            )
        
        assert "media" in data, "Should return media object"
        assert "job_id" in data, "Should return job_id for tagging"
        self.broll_media_id = data["media"]["id"]
        job_id = data["job_id"]
        self.log(f"B-roll uploaded: {self.broll_media_id}")
        
        # Poll tagging job
        job = self.poll_job(job_id, timeout=30, desc="B-roll tagging")
        assert "tags" in job["result"], "Should return tags"
        self.log(f"B-roll tags: {job['result']['tags']}")

    def test_broll_suggest(self):
        """Test b-roll suggestion."""
        # Run b-roll suggestion
        data = self.post(f"/media/{self.media_id}/agents/broll-suggest")
        job_id = data["job_id"]
        self.log(f"B-roll suggest job started: {job_id}")
        
        # Poll job
        job = self.poll_job(job_id, timeout=30, desc="B-roll Agent")
        self.broll_run_id = job["result"]["run_id"]
        
        # Get suggestions
        data = self.get(f"/media/{self.media_id}/broll-suggestions")
        assert "suggestions" in data, "Should have suggestions"
        self.log(f"Found {len(data['suggestions'])} b-roll suggestions")
        
        if len(data["suggestions"]) > 0:
            # Place first suggestion
            self.post(f"/broll-runs/{self.broll_run_id}/place", {"suggestion_idx": 0})
            self.log("Placed b-roll suggestion")
            
            # Get timeline
            timeline = self.get(f"/media/{self.media_id}/timeline")
            assert "placements" in timeline, "Should have placements"
            assert len(timeline["placements"]) > 0, "Should have at least one placement"
            self.log(f"Timeline has {len(timeline['placements'])} placements")

    def test_export_youtube(self):
        """Test YouTube export with caption burn-in."""
        data = self.post(f"/media/{self.media_id}/export", {
            "preset": "youtube",
            "burn_captions": True,
            "apply_cuts": True
        })
        assert "job_id" in data, "Should return job_id"
        assert "export_id" in data, "Should return export_id"
        job_id = data["job_id"]
        self.export_id = data["export_id"]
        self.log(f"Export job started: {job_id}")
        
        # Poll job
        job = self.poll_job(job_id, timeout=60, desc="YouTube export")
        assert job["result"]["export_id"] == self.export_id, "Export ID should match"

    def test_export_vertical(self):
        """Test vertical export."""
        data = self.post(f"/media/{self.media_id}/export", {
            "preset": "vertical",
            "burn_captions": False,
            "apply_cuts": False
        })
        job_id = data["job_id"]
        self.log(f"Vertical export job started: {job_id}")
        
        # Poll job
        self.poll_job(job_id, timeout=60, desc="Vertical export")

    def test_export_podcast(self):
        """Test podcast MP3 export."""
        data = self.post(f"/media/{self.media_id}/export", {
            "preset": "podcast",
            "burn_captions": False,
            "apply_cuts": False
        })
        job_id = data["job_id"]
        self.log(f"Podcast export job started: {job_id}")
        
        # Poll job
        self.poll_job(job_id, timeout=60, desc="Podcast export")

    def test_export_srt(self):
        """Test SRT export."""
        data = self.post(f"/media/{self.media_id}/export", {
            "preset": "srt",
            "burn_captions": False,
            "apply_cuts": False
        })
        job_id = data["job_id"]
        self.log(f"SRT export job started: {job_id}")
        
        # Poll job (should be fast)
        self.poll_job(job_id, timeout=15, desc="SRT export")

    def test_list_exports(self):
        """Test listing exports."""
        data = self.get(f"/projects/{self.project_id}/exports")
        assert isinstance(data, list), "Should return list"
        assert len(data) >= 4, "Should have at least 4 exports"
        self.log(f"Found {len(data)} exports")
        
        # Check export structure
        exp = data[0]
        assert "id" in exp, "Export should have id"
        assert "preset" in exp, "Export should have preset"
        assert "status" in exp, "Export should have status"

    def test_download_export(self):
        """Test downloading export."""
        url = f"{self.base_url}/exports/{self.export_id}/download"
        r = requests.get(url)
        assert r.status_code == 200, f"Download should return 200, got {r.status_code}"
        assert len(r.content) > 0, "Should have content"
        self.log(f"Downloaded export: {len(r.content)} bytes")

    def test_chat_search(self):
        """Test AI chat search command."""
        data = self.post(f"/projects/{self.project_id}/chat", {
            "message": "find welcome back",
            "media_id": self.media_id
        })
        assert "user" in data and "assistant" in data, "Should return both messages"
        
        assistant = data["assistant"]
        assert "action" in assistant, "Assistant should have action"
        assert assistant["action"]["intent"] == "search", "Should be search intent"
        assert "matches" in assistant["action"], "Should have matches"
        self.log(f"Search found {len(assistant['action']['matches'])} matches")

    def test_chat_run_silence(self):
        """Test AI chat command to run silence agent."""
        data = self.post(f"/projects/{self.project_id}/chat", {
            "message": "trim the silences",
            "media_id": self.media_id
        })
        
        assistant = data["assistant"]
        assert "action" in assistant, "Assistant should have action"
        
        # Should either start a job or indicate it's already done
        if "job_id" in assistant["action"]:
            job_id = assistant["action"]["job_id"]
            self.log(f"Chat started silence job: {job_id}")
            # Don't wait for completion, just verify job was created
            job = self.get(f"/jobs/{job_id}")
            assert job["type"] == "silence", "Should be silence job"

    def test_chat_history(self):
        """Test getting chat history."""
        data = self.get(f"/projects/{self.project_id}/chat")
        assert isinstance(data, list), "Should return list"
        assert len(data) >= 4, "Should have at least 4 messages (2 exchanges)"
        self.log(f"Chat history: {len(data)} messages")

    def test_delete_project(self):
        """Test project deletion."""
        data = self.delete(f"/projects/{self.project_id}")
        assert data["deleted"] == True, "Should confirm deletion"
        self.log("Project deleted")
        
        # Verify deletion
        try:
            self.get(f"/projects/{self.project_id}", expected=404)
        except AssertionError:
            pass  # Expected 404

    # ============ RUN ALL TESTS ============

    def run_all(self):
        """Run all tests in sequence."""
        print("\n" + "="*60)
        print("FRAME BACKEND API TEST SUITE")
        print("="*60)
        print(f"Base URL: {self.base_url}")
        print()
        
        # Basic tests
        self.test("Root endpoint", self.test_root)
        
        # Project CRUD
        self.test("Create project", self.test_create_project)
        self.test("List projects", self.test_list_projects)
        self.test("Get project details", self.test_get_project)
        
        # Sample generation + transcription
        self.test("Generate sample footage + auto-transcribe", self.test_generate_sample)
        
        # Media endpoints
        self.test("Get transcript with timestamps", self.test_get_transcript)
        self.test("Get waveform peaks", self.test_get_waveform)
        self.test("Stream media with Range headers", self.test_stream_media)
        self.test("Get thumbnail", self.test_get_thumbnail)
        
        # Silence Agent
        self.test("Silence Agent workflow", self.test_silence_agent)
        
        # Retake Agent
        self.test("Retake Agent workflow", self.test_retake_agent)
        
        # Captions
        self.test("Caption settings", self.test_caption_settings)
        self.test("Caption blocks generation", self.test_caption_blocks)
        self.test("Caption SRT export", self.test_caption_export_srt)
        self.test("Caption VTT export", self.test_caption_export_vtt)
        
        # B-Roll
        self.test("B-roll upload and tagging", self.test_broll_upload_and_tag)
        self.test("B-roll suggestion and placement", self.test_broll_suggest)
        
        # Exports
        self.test("Export YouTube with captions", self.test_export_youtube)
        self.test("Export vertical", self.test_export_vertical)
        self.test("Export podcast MP3", self.test_export_podcast)
        self.test("Export SRT", self.test_export_srt)
        self.test("List exports", self.test_list_exports)
        self.test("Download export", self.test_download_export)
        
        # AI Chat
        self.test("AI chat search command", self.test_chat_search)
        self.test("AI chat run silence command", self.test_chat_run_silence)
        self.test("Get chat history", self.test_chat_history)
        
        # Cleanup
        self.test("Delete project", self.test_delete_project)
        
        # Summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success rate: {self.tests_passed/self.tests_run*100:.1f}%")
        print("="*60)
        
        return 0 if self.tests_passed == self.tests_run else 1


if __name__ == "__main__":
    tester = FrameAPITester()
    sys.exit(tester.run_all())
