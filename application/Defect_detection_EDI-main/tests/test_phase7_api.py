"""End-to-end FastAPI backend tests for NEU-DET YOLO11n integration."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from inspector.config import NEU_DET_DATASET_DIR
from service.main import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


def _make_clean_png_bytes() -> bytes:
    img = Image.new("RGB", (200, 200), (140, 140, 140))
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, 190, 190], fill=(145, 145, 145))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


def test_health_and_categories(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    sys_h = client.get("/api/system-health")
    assert sys_h.status_code == 200
    assert sys_h.json()["status"] == "OK"

    cats = client.get("/api/categories")
    assert cats.status_code == 200
    names = [c["id"] for c in cats.json()]
    assert names == ["NEU-DET"]

    ds = client.get("/api/dataset")
    assert ds.status_code == 200
    ds_body = ds.json()
    assert ds_body["available"] is True
    assert ds_body["summary"]["total_images"] == 1439
    assert ds_body["summary"]["total_annotations"] == 1439
    assert ds_body["summary"]["splits"] == {"train": 1151, "val": 143, "test": 145}


def test_models_registry_and_reload(client: TestClient) -> None:
    r = client.get("/api/models")
    assert r.status_code == 200
    body = r.json()
    assert body["total_slots"] == 1
    assert body["loaded_count"] == 1
    assert body["items"][0]["loaded"] is True

    rel = client.post("/api/models/reload")
    assert rel.status_code == 200
    assert rel.json()["ok"] is True


def test_inspect_neudet_image_review_and_reports_e2e(client: TestClient) -> None:
    test_img = NEU_DET_DATASET_DIR / "images" / "test" / "patches_50.jpg"
    assert test_img.is_file(), f"Missing NEU-DET test image: {test_img}"

    with test_img.open("rb") as fh:
        r = client.post(
            "/api/inspect",
            data={"category": "NEU-DET", "operator": "pytest", "batch_id": "T-NEU"},
            files={"file": (test_img.name, fh.read(), "image/jpeg")},
        )
    assert r.status_code == 200, r.text
    insp = r.json()
    assert insp["category"] == "NEU-DET"
    assert insp["verdict"] == "ANOMALOUS"
    yolo = insp["branch_outputs"]["yolo"]
    assert yolo["loaded"] is True
    assert len(yolo["boxes"]) >= 1
    assert yolo["boxes"][0]["defect_class"] in {
        "crazing",
        "inclusion",
        "patches",
        "pitted_surface",
        "rolled-in_scale",
        "scratches",
    }
    assert "bbox_px" in yolo["boxes"][0]
    assert insp["image_url"].startswith("/api/storage/")
    assert insp["overlay_url"].startswith("/api/storage/")

    # Fetch persisted SQLite record
    got = client.get(f"/api/inspections/{insp['id']}")
    assert got.status_code == 200
    assert got.json()["id"] == insp["id"]

    # Fetch stored original and annotated images
    assert client.get(insp["image_url"]).status_code == 200
    assert client.get(insp["overlay_url"]).status_code == 200

    # Submit reviewer override and confirm original AI verdict is preserved
    rev = client.post(
        f"/api/review/{insp['id']}",
        json={"decision": "NORMAL", "reason": "Pytest override check", "reviewer": "qa"},
    )
    assert rev.status_code == 200
    rev_body = rev.json()
    assert rev_body["original_ai_verdict"] == insp["ai_verdict"]
    assert rev_body["effective_verdict"] == "NORMAL"

    # Reject unknown category cleanly
    bad = client.post(
        "/api/inspect",
        data={"category": "MPDD_fake"},
        files={"file": ("clean.png", _make_clean_png_bytes(), "image/png")},
    )
    assert bad.status_code == 400

    # Reports CSV & PDF export
    csv_r = client.get("/api/reports/export/csv")
    assert csv_r.status_code == 200
    assert insp["id"] in csv_r.text

    pdf_r = client.get("/api/reports/export/pdf")
    assert pdf_r.status_code == 200
    assert pdf_r.content.startswith(b"%PDF")
