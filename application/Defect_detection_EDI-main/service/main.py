"""FastAPI application for Shield Sight NEU-DET Inspection System."""

from __future__ import annotations

import csv
import io
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from PIL import Image
from pydantic import BaseModel
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from inspector.config import (
    CATEGORIES,
    MODELS_DIR,
    NEU_DET_CLASSES,
    NEU_DET_DATASET_DIR,
    NEU_DET_WEIGHTS_PATH,
    ROOT_DIR,
    load_category_config,
    validate_category,
)
from service.db import (
    STORAGE_DIR,
    InspectionRecord,
    ModelRunRecord,
    ReviewRecord,
    SessionLocal,
    init_db,
)
from service.pipeline import InspectionEngine

app = FastAPI(
    title="Shield Sight NEU-DET Inspection API",
    version="1.0.0",
    description="Steel Surface Defect Detection Service powered by trained YOLO11n (NEU-DET).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine_singleton: InspectionEngine | None = None


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_engine() -> InspectionEngine:
    global engine_singleton
    if engine_singleton is None:
        engine_singleton = InspectionEngine()
    return engine_singleton


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    eng = get_engine()
    db = SessionLocal()
    try:
        for info in eng.registry.list_models():
            db.add(
                ModelRunRecord(
                    model_type=info.model_type,
                    category=info.category,
                    version=info.version,
                    artifact_path=str(info.artifact_path or ""),
                    loaded=1 if info.loaded else 0,
                    metrics_json=json.dumps(info.metadata.get("metrics_val", {})),
                )
            )
        db.commit()
    finally:
        db.close()


def _serialize_inspection(rec: InspectionRecord, reviews: list[ReviewRecord] | None = None) -> dict[str, Any]:
    return {
        "id": rec.id,
        "category": rec.category,
        "kind": rec.kind,
        "camera": rec.camera,
        "operator": rec.operator,
        "batch_id": rec.batch_id,
        "timestamp": rec.created_at.isoformat() if rec.created_at else "",
        "verdict": rec.effective_verdict,
        "ai_verdict": rec.ai_verdict,
        "score": rec.score,
        "confidence": rec.confidence,
        "latency_ms": rec.latency_ms,
        "reason_codes": json.loads(rec.reason_codes_json or "[]"),
        "explanation": rec.explanation,
        "model_versions": json.loads(rec.model_versions_json or "{}"),
        "thresholds": json.loads(rec.thresholds_json or "{}"),
        "branch_outputs": json.loads(rec.branch_outputs_json or "{}"),
        "image_url": f"/api/storage/{rec.image_rel_path}" if rec.image_rel_path else "",
        "heatmap_url": f"/api/storage/{rec.heatmap_rel_path}" if rec.heatmap_rel_path else "",
        "mask_url": f"/api/storage/{rec.mask_rel_path}" if rec.mask_rel_path else "",
        "overlay_url": f"/api/storage/{rec.overlay_rel_path}" if rec.overlay_rel_path else "",
        "review_status": rec.review_status,
        "reviews": [
            {
                "id": rv.id,
                "original_verdict": rv.original_verdict,
                "reviewer_decision": rv.reviewer_decision,
                "reason": rv.reason,
                "reviewer": rv.reviewer,
                "created_at": rv.created_at.isoformat() if rv.created_at else "",
            }
            for rv in (reviews or [])
        ],
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "shieldsight-neudet-inspector"}


@app.get("/api/categories")
def list_categories() -> list[dict[str, Any]]:
    out = []
    for cat, meta in CATEGORIES.items():
        cfg = load_category_config(cat)
        out.append(
            {
                "id": cat,
                "display_name": meta["display_name"],
                "kind": meta["kind"],
                "geometry_enabled": meta["geometry_enabled"],
                "has_fg_mask": meta["has_fg_mask"],
                "native_resolution": meta["native_resolution"],
                "input_size": list(cfg.input_size),
                "anomaly_model": cfg.anomaly_model,
                "anomaly_threshold": cfg.anomaly_threshold,
                "review_margin": cfg.review_margin,
                "yolo_conf_threshold": cfg.yolo_conf_threshold,
                "fusion_mode": cfg.fusion_mode,
            }
        )
    return out


@app.post("/api/inspect")
@app.post("/inspect")
async def inspect_image(
    category: str = Form("NEU-DET"),
    camera: str = Form("Web Upload"),
    operator: str = Form("Quality Engineer"),
    batch_id: str = Form("LIVE-001"),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        validate_category(category)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if file is None:
        raise HTTPException(status_code=400, detail="Provide an uploaded `file`.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {exc}")

    eng = get_engine()
    res = eng.run_inspection(
        image=img,
        category=category,
        camera=camera,
        operator=operator,
        batch_id=batch_id,
    )

    rec = InspectionRecord(
        id=res["id"],
        category=res["category"],
        kind=res["kind"],
        camera=res["camera"],
        operator=res["operator"],
        batch_id=res["batch_id"],
        ai_verdict=res["ai_verdict"],
        effective_verdict=res["verdict"],
        score=res["score"],
        confidence=res["confidence"],
        latency_ms=res["latency_ms"],
        reason_codes_json=json.dumps(res["reason_codes"]),
        explanation=res["explanation"],
        model_versions_json=json.dumps(res["model_versions"]),
        thresholds_json=json.dumps(res["thresholds"]),
        branch_outputs_json=json.dumps(res["branch_outputs"]),
        image_rel_path=res["paths"]["image_rel_path"],
        heatmap_rel_path=res["paths"]["heatmap_rel_path"],
        mask_rel_path=res["paths"]["mask_rel_path"],
        overlay_rel_path=res["paths"]["overlay_rel_path"],
        review_status="PENDING" if res["verdict"] == "REVIEW" else "NONE",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return _serialize_inspection(rec)


@app.get("/api/inspections")
@app.get("/inspections")
def list_inspections(
    search: str | None = None,
    category: str | None = None,
    result: str | None = None,
    operator: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(InspectionRecord).order_by(desc(InspectionRecord.created_at)).limit(limit)
    rows = db.execute(stmt).scalars().all()
    out: list[dict[str, Any]] = []
    term = search.strip().lower() if search else ""
    for r in rows:
        if category and category != "ALL" and r.category != category:
            continue
        if result and result != "ALL" and r.effective_verdict != result:
            continue
        if operator and operator != "ALL" and r.operator != operator:
            continue
        if term and term not in f"{r.id} {r.category} {r.batch_id} {r.explanation}".lower():
            continue
        out.append(_serialize_inspection(r))
    return out


@app.get("/api/inspections/{inspection_id}")
@app.get("/inspections/{inspection_id}")
def get_inspection(inspection_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    rec = db.get(InspectionRecord, inspection_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Inspection {inspection_id} not found")
    reviews = (
        db.execute(
            select(ReviewRecord)
            .where(ReviewRecord.inspection_id == inspection_id)
            .order_by(desc(ReviewRecord.created_at))
        )
        .scalars()
        .all()
    )
    return _serialize_inspection(rec, reviews=reviews)


class ReviewPayload(BaseModel):
    inspection_id: str | None = None
    decision: str  # NORMAL | ANOMALOUS | REINSPECT
    reason: str = ""
    reviewer: str = "Quality Engineer"


@app.post("/api/review/{inspection_id}")
@app.post("/api/review")
@app.post("/review")
def submit_review(
    payload: ReviewPayload,
    inspection_id: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    iid = inspection_id or payload.inspection_id
    if not iid:
        raise HTTPException(status_code=400, detail="inspection_id is required")
    rec = db.get(InspectionRecord, iid)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Inspection {iid} not found")

    decision = payload.decision.upper()
    if decision not in {"NORMAL", "ANOMALOUS", "REINSPECT", "PASS", "DEFECT"}:
        raise HTTPException(status_code=400, detail=f"Invalid review decision: {payload.decision}")
    norm_decision = (
        "NORMAL"
        if decision == "PASS"
        else ("ANOMALOUS" if decision == "DEFECT" else decision)
    )

    rv = ReviewRecord(
        inspection_id=iid,
        original_verdict=rec.ai_verdict,
        reviewer_decision=norm_decision,
        reason=payload.reason,
        reviewer=payload.reviewer,
    )
    db.add(rv)
    if norm_decision in {"NORMAL", "ANOMALOUS"}:
        rec.effective_verdict = norm_decision
    rec.review_status = f"OVERRIDDEN:{norm_decision}" if norm_decision != rec.ai_verdict else "CONFIRMED"
    db.commit()
    return {
        "ok": True,
        "inspection_id": iid,
        "original_ai_verdict": rec.ai_verdict,
        "effective_verdict": rec.effective_verdict,
        "review_status": rec.review_status,
    }


@app.get("/api/review-queue")
def get_review_queue(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    stmt = (
        select(InspectionRecord)
        .where(
            (InspectionRecord.effective_verdict == "REVIEW")
            | (InspectionRecord.review_status.like("OVERRIDDEN:%"))
            | (InspectionRecord.review_status == "PENDING")
        )
        .order_by(desc(InspectionRecord.created_at))
    )
    rows = db.execute(stmt).scalars().all()
    return [_serialize_inspection(r) for r in rows]


@app.get("/api/models")
@app.get("/models")
def list_models() -> dict[str, Any]:
    eng = get_engine()
    infos = eng.registry.list_models()
    items = [
        {
            "model_type": i.model_type,
            "category": i.category,
            "loaded": i.loaded,
            "backend": i.backend,
            "version": i.version,
            "threshold": i.threshold,
            "artifact_path": i.artifact_path.relative_to(ROOT_DIR.parent).as_posix()
            if i.artifact_path and ROOT_DIR.parent in i.artifact_path.parents
            else (str(i.artifact_path) if i.artifact_path else None),
            "detail": i.detail,
            "metrics_val": i.metadata.get("metrics_val", {}),
        }
        for i in infos
    ]
    loaded_count = sum(1 for x in items if x["loaded"])
    return {
        "models_dir": NEU_DET_WEIGHTS_PATH.parent.as_posix(),
        "loaded_count": loaded_count,
        "total_slots": len(items),
        "items": items,
    }


@app.post("/api/models/reload")
def reload_models() -> dict[str, Any]:
    eng = get_engine()
    eng.reload_models()
    res = list_models()
    return {"ok": True, **res}


@app.post("/api/models/upload")
async def upload_model_file(
    model_type: str = Form("yolo_seg"),
    category: str = Form("NEU-DET"),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    if model_type not in {"yolo_seg", "yolo", "yolo11n"}:
        raise HTTPException(status_code=400, detail=f"Invalid model_type: {model_type}")
    validate_category(category)
    filename = Path(file.filename or "best.pt").name
    if Path(filename).suffix.lower() not in {".pt", ".json"}:
        raise HTTPException(
            status_code=400,
            detail="Only .pt or metadata .json files are accepted.",
        )

    dest_dir = MODELS_DIR / "yolo_seg" / category
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / filename
    with dest_path.open("wb") as fh:
        shutil.copyfileobj(file.file, fh)

    eng = get_engine()
    eng.reload_models()
    return {"ok": True, "saved_to": dest_path.as_posix(), "status": list_models()}


@app.get("/api/dataset")
def get_dataset_stats() -> dict[str, Any]:
    if not NEU_DET_DATASET_DIR.is_dir():
        return {"available": False, "detail": "NEU-DET dataset directory not found."}

    img_exts = {".jpg", ".jpeg", ".png", ".bmp"}
    splits_imgs: dict[str, int] = {}
    splits_lbls: dict[str, int] = {}
    splits_boxes: dict[str, int] = {}
    class_box_counts: dict[str, int] = {name: 0 for name in NEU_DET_CLASSES}
    class_img_counts: dict[str, int] = {name: 0 for name in NEU_DET_CLASSES}
    missing_pairs = 0
    total_images = 0
    total_annotations = 0
    total_boxes = 0

    for split in ("train", "val", "test"):
        img_dir = NEU_DET_DATASET_DIR / "images" / split
        lbl_dir = NEU_DET_DATASET_DIR / "labels" / split
        imgs = (
            [p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in img_exts]
            if img_dir.is_dir()
            else []
        )
        lbls = (
            [p for p in lbl_dir.iterdir() if p.is_file() and p.suffix.lower() == ".txt"]
            if lbl_dir.is_dir()
            else []
        )
        img_stems = {p.stem for p in imgs}
        lbl_stems = {p.stem for p in lbls}
        missing_pairs += len(img_stems - lbl_stems) + len(lbl_stems - img_stems)

        for img_p in imgs:
            prefix = img_p.stem.rsplit("_", 1)[0]
            if prefix in class_img_counts:
                class_img_counts[prefix] += 1

        split_box_count = 0
        for lbl_p in lbls:
            for line in lbl_p.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) == 5:
                    try:
                        cid = int(parts[0])
                        if 0 <= cid < len(NEU_DET_CLASSES):
                            class_box_counts[NEU_DET_CLASSES[cid]] += 1
                            split_box_count += 1
                    except ValueError:
                        pass

        splits_imgs[split] = len(imgs)
        splits_lbls[split] = len(lbls)
        splits_boxes[split] = split_box_count
        total_images += len(imgs)
        total_annotations += len(lbls)
        total_boxes += split_box_count

    return {
        "available": True,
        "summary": {
            "total_images": total_images,
            "total_annotations": total_annotations,
            "total_boxes": total_boxes,
            "missing_pairs": missing_pairs,
            "num_classes": len(NEU_DET_CLASSES),
            "image_resolution": "200 × 200",
            "splits": splits_imgs,
            "split_annotations": splits_lbls,
            "split_boxes": splits_boxes,
            "classes": NEU_DET_CLASSES,
            "class_details": [
                {
                    "id": idx,
                    "name": name,
                    "images": class_img_counts[name],
                    "boxes": class_box_counts[name],
                }
                for idx, name in enumerate(NEU_DET_CLASSES)
            ],
        },
        "categories": [
            {
                "category": "NEU-DET",
                "kind": "object-detection",
                "train_images": splits_imgs.get("train", 0),
                "val_images": splits_imgs.get("val", 0),
                "test_images": splits_imgs.get("test", 0),
                "total_images": total_images,
            }
        ],
    }


@app.get("/api/samples")
def get_val_samples() -> list[dict[str, Any]]:
    return []


@app.get("/api/dashboard")
def get_dashboard(db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = db.execute(select(InspectionRecord).order_by(desc(InspectionRecord.created_at))).scalars().all()
    total = len(rows)
    normal = sum(1 for r in rows if r.effective_verdict == "NORMAL")
    anomalous = sum(1 for r in rows if r.effective_verdict == "ANOMALOUS")
    review = sum(1 for r in rows if r.effective_verdict == "REVIEW")
    avg_ms = sum(r.latency_ms for r in rows) / total if total else 0.0
    by_cat: dict[str, dict[str, int]] = {}
    for r in rows:
        bucket = by_cat.setdefault(r.category, {"total": 0, "anomalous": 0})
        bucket["total"] += 1
        if r.effective_verdict == "ANOMALOUS":
            bucket["anomalous"] += 1

    eng = get_engine()
    loaded_models = sum(1 for i in eng.registry.list_models() if i.loaded)
    return {
        "total_inspected": total,
        "normal": normal,
        "anomalous": anomalous,
        "review_required": review,
        "pass_rate": round((normal / total) * 100.0, 2) if total else 0.0,
        "avg_latency_ms": round(avg_ms, 1),
        "loaded_models": loaded_models,
        "category_breakdown": [
            {"category": k, "total": v["total"], "anomalous": v["anomalous"]}
            for k, v in sorted(by_cat.items())
        ],
        "recent": [_serialize_inspection(r) for r in rows[:10]],
    }


@app.get("/api/reports")
def get_reports(
    category: str | None = None,
    result: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    items = list_inspections(category=category, result=result, limit=500, db=db)
    return {"count": len(items), "items": items}


@app.get("/api/reports/export/csv")
def export_reports_csv(
    category: str | None = None,
    result: str | None = None,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    items = list_inspections(category=category, result=result, limit=500, db=db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "timestamp",
            "category",
            "kind",
            "ai_verdict",
            "effective_verdict",
            "score",
            "reason_codes",
            "latency_ms",
            "operator",
            "review_status",
        ]
    )
    for it in items:
        writer.writerow(
            [
                it["id"],
                it["timestamp"],
                it["category"],
                it["kind"],
                it["ai_verdict"],
                it["verdict"],
                it["score"],
                ";".join(it["reason_codes"]),
                it["latency_ms"],
                it["operator"],
                it["review_status"],
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=shieldsight-neudet-report.csv"},
    )


@app.get("/api/reports/export/pdf")
def export_reports_pdf(
    category: str | None = None,
    result: str | None = None,
    db: Session = Depends(get_db),
) -> Response:
    items = list_inspections(category=category, result=result, limit=50, db=db)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 48
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Shield Sight NEU-DET Visual Inspection Report")
    y -= 18
    c.setFont("Helvetica", 9)
    c.drawString(
        40,
        y,
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()} | Records: {len(items)}",
    )
    y -= 24

    for it in items:
        if y < 90:
            c.showPage()
            y = h - 48
        c.setFont("Helvetica-Bold", 9)
        c.drawString(
            40,
            y,
            f"{it['id']}  |  {it['category']}  |  Verdict: {it['verdict']} (AI: {it['ai_verdict']})  |  Score: {it['score']:.3f}",
        )
        y -= 13
        c.setFont("Helvetica", 8)
        c.drawString(
            48,
            y,
            f"Reasons: {', '.join(it['reason_codes']) or '—'} | Latency: {it['latency_ms']} ms | Operator: {it['operator']}",
        )
        y -= 16

    c.save()
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=shieldsight-neudet-report.pdf"},
    )


@app.get("/api/system-health")
def system_health() -> dict[str, Any]:
    eng = get_engine()
    infos = eng.registry.list_models()
    loaded = sum(1 for i in infos if i.loaded)
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(str(ROOT_DIR))
    return {
        "status": "OK",
        "subsystems": [
            {"name": "FastAPI Inspection Engine", "status": "OK", "detail": "Online"},
            {
                "name": "NEU-DET YOLO11n Model",
                "status": "OK" if loaded > 0 else "WARN",
                "detail": (
                    f"Loaded {NEU_DET_WEIGHTS_PATH.name} (6 steel defect classes)"
                    if loaded > 0
                    else f"Weights not loaded ({NEU_DET_WEIGHTS_PATH})"
                ),
            },
            {
                "name": "Database Persistence",
                "status": "OK",
                "detail": "SQLite / SQLAlchemy active",
            },
        ],
        "resources": [
            {"name": "CPU Usage", "value": round(psutil.cpu_percent(interval=0.1), 1), "unit": "%"},
            {"name": "Memory Used", "value": round(vm.percent, 1), "unit": "%"},
            {"name": "Disk Used", "value": round(disk.percent, 1), "unit": "%"},
        ],
    }


@app.get("/api/storage/{rel_path:path}")
def serve_storage_file(rel_path: str) -> FileResponse:
    target = (STORAGE_DIR / rel_path).resolve()
    if not target.is_file() or STORAGE_DIR.resolve() not in target.parents:
        raise HTTPException(status_code=404, detail="Stored artifact not found")
    return FileResponse(target)
