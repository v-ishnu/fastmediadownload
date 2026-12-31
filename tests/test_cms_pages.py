from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.page_service import PageService, sanitize_rich_html

EXPECTED_SLUGS = {
    "about",
    "contact",
    "privacy-policy",
    "terms-of-service",
    "copyright",
    "disclaimer",
}


def _make_client(tmp_path: Path, admin_token: str = "test-admin-secret") -> TestClient:
    settings = Settings(
        features_db_path=tmp_path / "data" / "features.db",
        temp_dir=tmp_path / "tmp",
        admin_api_token=admin_token,
    )
    app = create_app(settings)
    return TestClient(app)


def test_sanitizer_blocks_xss_vectors() -> None:
    malicious = (
        '<h2>Legal</h2>'
        '<script>alert("xss")</script>'
        '<iframe src="https://evil.example.com"></iframe>'
        '<svg onload="alert(1)"><circle /></svg>'
        '<p onclick="evil()">Safe <a href="javascript:alert(1)">bad</a> '
        '<a href="https://example.com" target="_blank">good</a></p>'
    )
    cleaned = sanitize_rich_html(malicious)
    assert "<script" not in cleaned.lower()
    assert "alert(" not in cleaned.lower()
    assert "<iframe" not in cleaned.lower()
    assert "<svg" not in cleaned.lower()
    assert "onclick" not in cleaned.lower()
    assert "javascript:" not in cleaned.lower()
    assert 'href="https://example.com"' in cleaned
    assert 'rel="noopener noreferrer"' in cleaned
    assert "<h2>Legal</h2>" in cleaned


def test_all_six_pages_seeded_and_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "features.db"
    svc1 = PageService(db_path)
    pages = svc1.list_public_pages()
    assert {p["slug"] for p in pages} == EXPECTED_SLUGS

    # Re-initializing must not duplicate rows
    svc2 = PageService(db_path)
    assert len(svc2.list_public_pages()) == 6


def test_admin_auth_required_for_page_mutations(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        assert client.get("/api/admin/pages").status_code == 401
        assert (
            client.get(
                "/api/admin/pages",
                headers={"Authorization": "Bearer wrong-token"},
            ).status_code
            == 403
        )
        assert (
            client.put(
                "/api/admin/pages/about",
                json={"title": "Hack", "content": "<p>Nope</p>", "mode": "publish"},
            ).status_code
            == 401
        )


def test_draft_stays_private_and_publish_updates_public_and_persists(tmp_path: Path) -> None:
    headers = {"Authorization": "Bearer test-admin-secret"}
    with _make_client(tmp_path) as client:
        # Public initial content
        pub_before = client.get("/api/pages/privacy-policy").json()["page"]
        assert "No Accounts Required" in pub_before["content"]

        # Save draft (must NOT change public content)
        r_draft = client.put(
            "/api/admin/pages/privacy-policy",
            headers=headers,
            json={
                "title": "Privacy Policy (Draft Title)",
                "description": "Updated draft desc",
                "content": "<p>Draft secret text</p><script>alert(1)</script>",
                "seo_title": "Draft SEO",
                "seo_description": "Draft SEO desc",
                "canonical_url": "/privacy-policy",
                "mode": "draft",
            },
        )
        assert r_draft.status_code == 200
        draft_page = r_draft.json()["page"]
        assert draft_page["has_draft"] is True
        assert "<script" not in (draft_page["draft_content"] or "").lower()

        pub_after_draft = client.get("/api/pages/privacy-policy").json()["page"]
        assert "Draft secret text" not in pub_after_draft["content"]
        assert pub_after_draft["title"] == "Privacy Policy"

        # Publish update -> live on public endpoint
        r_pub = client.put(
            "/api/admin/pages/privacy-policy",
            headers=headers,
            json={
                "title": "Privacy Policy v2",
                "description": "Published desc",
                "content": "<p>Published updated privacy policy.</p>",
                "seo_title": "Privacy Policy v2 | fastmediadownload",
                "seo_description": "Updated privacy details",
                "canonical_url": "/privacy-policy",
                "mode": "publish",
            },
        )
        assert r_pub.status_code == 200
        assert r_pub.json()["page"]["has_draft"] is False

        pub_live = client.get("/api/pages/privacy-policy").json()["page"]
        assert pub_live["title"] == "Privacy Policy v2"
        assert "Published updated privacy policy." in pub_live["content"]

        # Audit log records both actions
        logs = client.get("/api/admin/pages", headers=headers).json()["audit_logs"]
        actions = [entry["action"] for entry in logs]
        assert "save_draft" in actions
        assert "publish" in actions

    # Restart simulation: new app reading same DB preserves published content
    with _make_client(tmp_path) as restarted:
        pub_restarted = restarted.get("/api/pages/privacy-policy").json()["page"]
        assert pub_restarted["title"] == "Privacy Policy v2"
        assert "Published updated privacy policy." in pub_restarted["content"]
