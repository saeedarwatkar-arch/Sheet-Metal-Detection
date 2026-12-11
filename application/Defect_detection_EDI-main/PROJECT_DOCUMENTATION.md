# Sheet Metal Detection and Identification — Project Documentation

## 1. Project Title and Introduction

**Project Title:** Sheet Metal Detection and Identification

**Sheet Metal Detection and Identification** is an end-to-end automated visual surface inspection web application for detecting and identifying surface defects on steel and sheet-metal components. It combines a trained **YOLO11n** object detection model (trained on the **NEU-DET** steel surface defect dataset) with a **Python FastAPI** inference backend, **SQLite** database persistence, and a **React + TypeScript + Vite** industrial inspection dashboard.

Operators and quality engineers can upload a steel surface image (or capture a frame from a browser webcam), run CPU inference using the trained `best.pt` model weights, inspect both the original and YOLO-annotated images side by side, review detected defect classes, confidence scores, and bounding boxes, log human verification decisions, and export inspection reports as CSV or PDF files.

---

## 2. Problem Statement

Manual visual inspection of rolled steel and sheet-metal surfaces on a manufacturing line is slow, tiring, and inconsistent—especially for fine surface flaws such as crazing, micro-inclusions, scratches, and pitted surfaces. Missed defects reduce product quality and cause downstream assembly failures, while false rejections increase scrap costs. An automated, consistent, and traceable computer-vision inspection console is needed to flag defective metal surfaces quickly, localize each defect with bounding boxes, and maintain an auditable inspection history.

---

## 3. Project Objectives

1. **Automated Defect Detection:** Detect and localize 6 standard NEU-DET steel surface defect classes (`crazing`, `inclusion`, `patches`, `pitted_surface`, `rolled-in_scale`, `scratches`) using a lightweight trained `YOLO11n` model (`best.pt`).
2. **Real-Time Web Inspection Workflow:** Provide a browser-based Live Inspection station where users upload an image, send it to a FastAPI backend, and view both the original and annotated prediction images.
3. **Explainable & Traceable Results:** Display per-defect class labels, confidence scores, normalized and pixel bounding boxes, and an automatic `NORMAL` / `ANOMALOUS` verdict.
4. **Persistence & Reporting:** Store every inspection record, image artifact, and human review override in SQLite (`shieldsight.db`) and support CSV and PDF report generation.
5. **Clean, Modular Architecture:** Keep the web application (`application/Defect_detection_EDI-main/`) logically separated from the dataset and training workspace (`model/NEU-DET-Project/`).

---

## 4. Technologies and Tools Used

| Layer | Technology / Library | Purpose |
| :--- | :--- | :--- |
| **Object Detection Model** | Ultralytics `YOLO11n` (`ultralytics==8.4.234`) | Multi-class surface defect detection (`best.pt`) |
| **Deep Learning Runtime** | PyTorch (`torch==2.15.0+cpu`), TorchVision (`0.29.2+cpu`) | CPU tensor execution for YOLO11n inference |
| **Image Processing** | Pillow (`13.0.0`), OpenCV (`opencv-python-headless==5.1.0.95`), NumPy (`2.5.5`) | Image loading, RGB conversion, and mask/overlay saving |
| **Backend API** | FastAPI (`0.167.0`), Uvicorn (`0.56.0`), Pydantic (`2.14.4`), `python-multipart` | REST API server and multipart image uploads |
| **Database & ORM** | SQLite + SQLAlchemy (`2.1.10`) | Persistent inspection, review, and model run logs |
| **Report Export** | Python `csv`, ReportLab (`5.1.3`) | CSV and PDF inspection report downloads |
| **Frontend Framework** | React (`19.2.0`), TypeScript (`5.8.3`), Vite (`6.2.0`) | Single-page web console and dev proxy |
| **Routing & Data Fetching** | TanStack Router (`1.114.0`), TanStack Query (`5.101.1`) | File-based client routing and API caching |
| **UI & Charts** | Tailwind CSS (`4.2.1`), shadcn/ui (Radix UI), Lucide Icons, Recharts (`2.15.4`), Sonner | Industrial dark UI, tables, zoom/pan viewer, charts |
| **Runtime Environment** | Python `3.14.5` (`.venv`), Node.js `v24.22.1` | Local backend and frontend execution on Windows |

---

## 5. Overall System Architecture

```text
+-------------------------------------------------------------------+
|  Frontend (React + Vite + TanStack Router) :5173                  |
|  - Live Inspection (/live): upload image -> POST /api/inspect     |
|  - Displays Original Image, Annotated Image, Boxes, Verdict       |
|  - Dashboard, History, Review Queue, Models, Dataset, Reports     |
+---------------------------------+---------------------------------+
                                  | Vite /api proxy -> http://127.0.0.1:8000
                                  v
+-------------------------------------------------------------------+
|  Backend (FastAPI + Uvicorn) :8000                                |
|  - service/main.py: REST endpoints + static storage serving       |
|  - service/pipeline.py: InspectionEngine orchestrator             |
|  - inspector/models/registry.py: resolves best.pt on startup      |
|  - inspector/models/yolo_seg.py: YOLO11n prediction & res.plot()  |
|  - inspector/fusion/rules.py: PASS (NORMAL) / FAIL (ANOMALOUS)    |
+---------------------------------+---------------------------------+
                                  |
         +------------------------+------------------------+
         v                                                 v
+-------------------------------+         +-------------------------------+
| SQLite & Local File Storage   |         | Trained Model & Dataset       |
| storage/shieldsight.db        |         | model/NEU-DET-Project/        |
| storage/inspections/<id>/     |         | - runs/yolo11n_neu_det/       |
|   original.png, overlay.png   |         |   weights/best.pt             |
+-------------------------------+         | - NEU-DET-YOLO/               |
                                          +-------------------------------+
```

---

## 6. Complete Folder Structure

```text
EDI_ESE/
└── Sheet-Metal-Detection/
    ├── README.md
    ├── application/
    │   └── Defect_detection_EDI-main/
    │       ├── .venv/                         # Isolated Python virtual environment
    │       ├── configs/                       # YAML configuration files
    │       │   ├── defaults.yaml              # Default imgsz=320, conf=0.25, device=cpu
    │       │   ├── models.yaml                # Active production model mapping
    │       │   ├── categories/NEU-DET.yaml    # NEU-DET category thresholds
    │       │   └── fusion/NEU-DET.yaml        # Rule-based verdict thresholds
    │       ├── inspector/                     # Core Python inspection package
    │       │   ├── config.py                  # Path resolution & YAML config loader
    │       │   ├── models/
    │       │   │   ├── base.py                # BaseModelPlugin & PredictionResult
    │       │   │   ├── registry.py            # ModelRegistry locating best.pt
    │       │   │   └── yolo_seg.py            # YOLO11n Ultralytics inference plugin
    │       │   └── fusion/
    │       │       └── rules.py               # NORMAL / ANOMALOUS decision logic
    │       ├── service/                       # FastAPI web service & persistence
    │       │   ├── db.py                      # SQLAlchemy models & SQLite setup
    │       │   ├── pipeline.py                # InspectionEngine & image saving
    │       │   └── main.py                    # FastAPI routes, dataset stats, exports
    │       ├── storage/                       # Runtime SQLite DB & saved images
    │       ├── tests/
    │       │   └── test_phase7_api.py         # End-to-end FastAPI + YOLO11n tests
    │       ├── shield-sight-quality-platform/ # React + TypeScript + Vite frontend
    │       │   ├── index.html                 # HTML shell & title
    │       │   ├── package.json               # Frontend dependencies & scripts
    │       │   ├── vite.config.ts             # Vite dev server & /api proxy
    │       │   └── src/
    │       │       ├── routes/                # App pages (live, dashboard, history, etc.)
    │       │       ├── components/            # UI primitives, AppShell, ImageViewer, panels
    │       │       ├── services/api.ts        # Typed Fetch client for /api/*
    │       │       ├── types/inspection.ts    # TypeScript domain models
    │       │       └── lib/session.tsx        # Client-side demo session state
    │       ├── requirements.txt               # Backend Python dependencies
    │       ├── pyproject.toml                 # Pytest & package metadata
    │       └── PROJECT_DOCUMENTATION.md       # This documentation file
    │
    └── model/
        └── NEU-DET-Project/
            ├── NEU-DET-YOLO/                  # Verified YOLO-format dataset
            │   ├── data.yaml                  # Dataset class & split definition
            │   ├── images/{train,val,test}/   # 1,439 steel surface images (200x200)
            │   └── labels/{train,val,test}/   # 1,439 YOLO .txt label files
            ├── runs/
            │   ├── yolo11n_neu_det/           # Training outputs, curves, results.csv
            │   │   └── weights/best.pt        # Trained YOLO11n weights (5.43 MB)
            │   ├── yolo11n_neu_det_test/      # Test-split evaluation plots
            │   ├── demo_predictions/          # Offline test prediction samples
            │   └── detect/                    # Offline notebook prediction outputs
            ├── neu_det_preparation.ipynb      # Dataset prep, training & eval notebook
            ├── testing.ipynb                  # Quick model inference check notebook
            ├── app.py                         # Legacy standalone Streamlit demo (unused by web app)
            ├── yolo11n.pt                     # Pretrained base YOLO11n weights
            └── requirements.txt               # Original training environment packages
```

---

## 7. NEU-DET Dataset Details (Verified Counts and Classes)

All counts below were verified directly against `model/NEU-DET-Project/NEU-DET-YOLO/`:

- **Total images:** `1,439` `.jpg` images (all `200 × 200` pixels)
- **Total YOLO annotation files:** `1,439` `.txt` files (`0` missing images, `0` missing labels, `0` empty labels, `0` invalid label lines)
- **Total annotated bounding boxes:** `3,332`
- **Number of defect classes:** `6`
- **Integrity note (Train/Test Duplicate):** One exact duplicate image pair exists across splits (`images/train/patches_101.jpg` and `images/test/patches_105.jpg`):
  - **File size:** both `19,829` bytes (`200 × 200`, `RGB`)
  - **MD5:** `24f39e0f91f95e4c785052ac4d3e49a6` (identical)
  - **SHA-256:** `4d2de82731b86cdbc7a66f2a9bfb01074bb4cb65e47bccf06b66470d53857071` (identical)
  - **Visual / pixel comparison:** byte-for-byte and pixel-for-pixel identical (`max_abs_diff = 0`).
  - **Annotations:** `labels/train/patches_101.txt` and `labels/test/patches_105.txt` both label `3` `patches` boxes in the same regions, with minor bounding-box coordinate differences (`e.g. width 0.255 vs 0.235`). No duplicates exist involving the `val` split.

| Split | Images | `.txt` Labels | Bounding Boxes |
| :--- | ---: | ---: | ---: |
| **Train** | 1,151 | 1,151 | 2,647 |
| **Validation (`val`)** | 143 | 143 | 330 |
| **Test** | 145 | 145 | 355 |
| **Total** | **1,439** | **1,439** | **3,332** |

| Class ID | Exact Class Name (`data.yaml`) | Total Images (by prefix) | Total Bounding Boxes |
| :---: | :--- | ---: | ---: |
| `0` | `crazing` | 239 (191 train / 23 val / 25 test) | 524 |
| `1` | `inclusion` | 240 (192 train / 24 val / 24 test) | 852 |
| `2` | `patches` | 240 (192 train / 24 val / 24 test) | 688 |
| `3` | `pitted_surface` | 240 (192 train / 24 val / 24 test) | 345 |
| `4` | `rolled-in_scale` | 240 (192 train / 24 val / 24 test) | 496 |
| `5` | `scratches` | 240 (192 train / 24 val / 24 test) | 427 |

*(Note: Because `neu_det_preparation.ipynb` processed the `train` portion of the downloaded Kaggle NEU-DET archive containing 1,439 images rather than 1,800, the actual disk dataset has 1,439 images. The dashboard's `/api/dataset` endpoint scans `NEU-DET-YOLO/` directly so displayed counts always match the real files on disk.)*

---

## 8. Dataset Preprocessing and YOLO Format

As implemented in `model/NEU-DET-Project/neu_det_preparation.ipynb`:
1. Raw Pascal VOC `.xml` bounding-box annotations (`xmin`, `ymin`, `xmax`, `ymax`) were parsed and converted into normalized YOLO text labels (one line per object):
   ```text
   <class_id> <x_center> <y_center> <width> <height>
   ```
   where all coordinates are normalized to `[0.0, 1.0]` relative to image width and height (`200 × 200`).
2. Images and matching `.txt` files were split into `train` (`1,151`), `val` (`143`), and `test` (`145`) folders using random seed `42`.
3. `NEU-DET-YOLO/data.yaml` defines `nc: 6` and the ordered list of 6 defect class names.
4. During training and inference, Ultralytics automatically resizes/letterboxes images to `imgsz=320` (`320 × 320`) and scales pixel values to `[0, 1]`.

---

## 9. YOLO11n Model Architecture and Role in This Project

- **Architecture:** `YOLO11n` (Nano variant of Ultralytics YOLO11), fused summary: **100 layers, 2,583,322 parameters, 6.4 GFLOPs**.
- **Role:** Serves as the sole active computer-vision defect detector in the application. Given an uploaded steel surface image, it predicts bounding boxes, defect class IDs (`0..5`), and confidence scores in a single forward pass on CPU.
- **Why YOLO11n:** Its small parameter count (`best.pt` is `5.43 MB` / `5,432,410` bytes) enables fast CPU inference without requiring a dedicated GPU server.

---

## 10. Model Training Details (From `args.yaml`)

Recorded in `model/NEU-DET-Project/runs/yolo11n_neu_det/args.yaml`:

- **Base Weights:** `yolo11n.pt` (pretrained=True)
- **Dataset Config:** `NEU-DET-YOLO/data.yaml` (`6` classes)
- **Epochs:** `40` (patience `8`)
- **Batch Size:** `8`
- **Input Image Size (`imgsz`):** `320`
- **Device:** `cpu` (`workers: 2`)
- **Optimizer:** `AdamW` (`lr0: 0.001`, `lrf: 0.01`, `momentum: 0.937`, `weight_decay: 0.0005`, `warmup_epochs: 3.0`)
- **Seed:** `42` (`deterministic: true`)
- **Augmentations:** `degrees: 5.0`, `translate: 0.05`, `scale: 0.15`, `shear: 2.0`, `fliplr: 0.5`, `hsv_h: 0.015`, `hsv_s: 0.3`, `hsv_v: 0.2`, `mosaic: 1.0`, `erasing: 0.4`

---

## 11. Model Evaluation Metrics (From `results.csv` & Notebook Test Evaluation)

**Validation Metrics across 40 Epochs (`runs/yolo11n_neu_det/results.csv`):**
- **Epoch 1:** Precision `0.51933`, Recall `0.41417`, mAP@50 `0.38267`, mAP@50-95 `0.16814`
- **Epoch 20:** Precision `0.61114`, Recall `0.57705`, mAP@50 `0.66793`, mAP@50-95 `0.33529`
- **Epoch 40 (Best & Final):**
  - **Precision:** `0.67845` (`67.85%`)
  - **Recall:** `0.68902` (`68.90%`)
  - **mAP@50:** `0.77015` (`77.02%`)
  - **mAP@50-95:** `0.44111` (`44.11%`)
  - **Total Training Time:** `3,785.34 seconds` (~63.1 minutes on CPU)

**Held-Out Test Split Evaluation — Existing Reported Metrics (`145` images, `355` instances, from `neu_det_preparation.ipynb`):**
- **Overall:** Precision `0.5996`, Recall `0.7257`, mAP@50 `0.7310`, mAP@50-95 `0.3866`
- **Per-Class mAP@50:**
  - `scratches`: `0.920` (P `0.622`, R `0.927`)
  - `patches`: `0.919` (P `0.788`, R `0.886`)
  - `inclusion`: `0.883` (P `0.627`, R `0.921`)
  - `pitted_surface`: `0.795` (P `0.763`, R `0.683`)
  - `rolled-in_scale`: `0.549` (P `0.442`, R `0.667`)
  - `crazing`: `0.320` (P `0.355`, R `0.271`)

> **Impact of the `train/patches_101.jpg` ↔ `test/patches_105.jpg` Duplicate on Evaluation:**
> - **Reported Training & Validation Metrics (`results.csv`):** **Unaffected.** Training used `train/` (`1,151` images) and epoch validation metrics were computed on `val/` (`143` images), which shares zero duplicate images with `train/` or `test/`.
> - **Reported Test-Set Metrics (`neu_det_preparation.ipynb`):** **Subject to minor train-to-test leakage.** Because `test/patches_105.jpg` (`1` of `145` test images, `0.69%`; `3` of `355` test instances, `0.85%`; `3` of `70` `patches` test boxes, `4.29%`) is pixel-identical to `train/patches_101.jpg`, the model saw this image during training. This can slightly inflate `patches` and overall test-set scores (partially offset by small box-coordinate differences between `patches_101.txt` and `patches_105.txt`).
> - **Corrected (Deduplicated) Test Metrics:** **Not computed** (dataset files were preserved unmodified and the model was not retrained or re-evaluated). Re-evaluating after removing `test/patches_105.jpg` from the test split would be required to obtain a strictly leak-free test score.

---

## 12. How the Trained `best.pt` Model Is Loaded

1. `inspector/config.py` resolves `NEU_DET_PROJECT_DIR` (checking `NEU_DET_PROJECT_DIR` env var, then `../../model/NEU-DET-Project`, then `../NEU-DET-Project`) and builds `NEU_DET_WEIGHTS_PATH = NEU_DET_PROJECT_DIR / "runs" / "yolo11n_neu_det" / "weights" / "best.pt"`.
2. On FastAPI startup (`service/main.py` -> `on_startup()`), `get_engine()` instantiates `InspectionEngine`, which initializes `ModelRegistry` (`inspector/models/registry.py`).
3. `ModelRegistry._find_artifact()` looks for custom weights in `models/` first, then falls back to `NEU_DET_WEIGHTS_PATH`.
4. `YoloSegPlugin._load()` (`inspector/models/yolo_seg.py`) loads `YOLO(str(path))` once into memory, extracts `self._yolo.names` (`{0: 'crazing', ..., 5: 'scratches'}`), and sets `backend = "ultralytics"`.

---

## 13. Backend Architecture and FastAPI Endpoints

Implemented in `service/main.py`, `service/pipeline.py`, and `service/db.py`:

| Method & Route | Description |
| :--- | :--- |
| `GET /api/health` | Basic liveness check (`{"status": "ok", "service": "shieldsight-neudet-inspector"}`). |
| `GET /api/system-health` | Reports engine status, whether `best.pt` is loaded, SQLite status, and CPU/memory/disk usage (`psutil`). |
| `GET /api/categories` | Returns active `NEU-DET` inspection configuration (`imgsz`, `yolo_conf_threshold`, etc.). |
| `POST /api/inspect` | Accepts multipart `file` upload + metadata (`category`, `camera`, `operator`, `batch_id`), runs YOLO11n, saves images and SQLite row, and returns full inspection JSON. |
| `GET /api/inspections` | Queries inspection history from SQLite with `search`, `category`, `result`, and `operator` filters. |
| `GET /api/inspections/{id}` | Returns one inspection record plus its `reviews` audit trail. |
| `POST /api/review/{id}` | Saves a human review (`NORMAL`, `ANOMALOUS`, `REINSPECT`) without overwriting `ai_verdict`. |
| `GET /api/review-queue` | Lists inspections flagged for review or overridden by a reviewer. |
| `GET /api/models` | Returns loaded model status (`yolo11n`, `NEU-DET`, `loaded`, `backend`, `threshold`). |
| `POST /api/models/reload` | Reloads the model registry. |
| `POST /api/models/upload` | Accepts `.pt` / `.json` model uploads into `models/`. |
| `GET /api/dataset` | Dynamically scans `NEU-DET-YOLO/` and returns verified split, image, label, and bounding-box statistics. |
| `GET /api/dashboard` | Aggregates SQLite counts (`total_inspected`, `normal`, `anomalous`, `pass_rate`, `avg_latency_ms`, `recent`). |
| `GET /api/reports` | Returns filtered inspection items for reporting. |
| `GET /api/reports/export/csv` | Streams a downloadable CSV report (`shieldsight-neudet-report.csv`). |
| `GET /api/reports/export/pdf` | Generates a downloadable A4 PDF report (`shieldsight-neudet-report.pdf`). |
| `GET /api/storage/{rel_path}` | Serves stored `original.png`, `overlay.png`, and `mask.png` files from `storage/`. |

---

## 14. Image Upload and Prediction Workflow (Step by Step)

1. User drags & drops or clicks **Upload Image** (or captures a webcam frame) on the **Live Inspection** (`/live`) page and clicks **Inspect Image**.
2. Frontend constructs a `FormData` payload (`file`, `category="NEU-DET"`, `camera`, `operator`, `batch_id`) and calls `api.inspectImage(fd)` (`POST /api/inspect`).
3. `service/main.py` validates the uploaded image bytes with `PIL.Image.open()` and calls `InspectionEngine.run_inspection()`.
4. `YoloSegPlugin.predict()` converts the image to RGB and runs:
   ```python
   self._yolo.predict(source=pil_img, imgsz=320, conf=0.25, device="cpu", verbose=False)[0]
   ```
5. The backend extracts every detected box (`defect_class`, `confidence`, normalized `bbox`, pixel `bbox_px`), generates the annotated image via `res.plot()` (converting BGR to RGB), and saves both `original.png` and `overlay.png` into `storage/inspections/<inspection_id>/`.
6. `evaluate_rule_fusion()` computes the verdict (`ANOMALOUS` or `NORMAL`) and explanation string.
7. `service/main.py` inserts the `InspectionRecord` into `storage/shieldsight.db` and returns JSON with `image_url`, `overlay_url`, `verdict`, `confidence`, `latency_ms`, and `branch_outputs.yolo.boxes`.
8. React renders the **Original Image** and **Annotated Prediction (YOLO11n)** side by side (plus interactive box overlays and full defect breakdown).

---

## 15. Bounding Box and Confidence Score Explanation

For each detected defect, the backend returns two bounding-box formats plus a confidence score:

- **Confidence (`0.0` – `1.0`):** Model certainty that the box contains the predicted defect class. Only detections with `confidence >= 0.25` are returned.
- **Normalized Box (`bbox`):** `{ x, y, w, h }` in `[0.0, 1.0]` relative to image width and height, where `(x, y)` is the top-left corner (`x1n, y1n`) and `(w, h)` is width and height (`x2n - x1n, y2n - y1n`). Used by `InspectionOverlays` to position CSS boxes cleanly at any zoom level.
- **Pixel Box (`bbox_px`):** `[x1, y1, x2, y2]` in original image pixel coordinates (e.g. `[63.9, 0.8, 106.7, 59.3]` on a `200 × 200` image). Displayed in the `YoloPanel` defect breakdown.

---

## 16. PASS / FAIL Decision Logic

Implemented in `inspector/fusion/rules.py` (`evaluate_rule_fusion`):

- **FAIL (`ANOMALOUS`):** Triggered whenever YOLO11n detects **1 or more** defects (`len(boxes) > 0`) at or above `conf = 0.25`. Reason code: `DEFECT_DETECTED`.
- **PASS (`NORMAL`):** Triggered whenever YOLO11n is loaded and detects **0 defects** (`len(boxes) == 0`). Reason code: `ALL_CHECKS_NORMAL`.
- **REVIEW:** Triggered only if the YOLO model weights failed to load (`MODEL_AWAITING_WEIGHTS`).
- Inactive branches (`Geometry` and `Anomaly`) are explicitly marked `SKIPPED` and do not block or alter the YOLO11n decision.

---

## 17. Frontend Architecture and Dashboard Pages

Built inside `shield-sight-quality-platform/src/` using TanStack Router (`src/routes/`):

| Route | File | Functionality & Data Source |
| :--- | :--- | :--- |
| `/` | `routes/index.tsx` | Login screen with role selector (`Operator`, `Quality Engineer`, `Admin`). *Client-side demo session (`localStorage`), no backend auth.* |
| `/dashboard` | `routes/dashboard.tsx` | KPI summary cards, category bar chart, active YOLO11n card, and recent inspections table (`GET /api/dashboard`, `/api/models`). |
| `/live` | `routes/live.tsx` | Image upload, drag-and-drop, browser webcam capture, Original & Annotated side-by-side viewer, interactive boxes, pipeline bar, verdict, defect list, and quick review buttons (`POST /api/inspect`, `POST /api/review/{id}`). |
| `/history` | `routes/history.index.tsx` | Searchable and filterable table of all SQLite inspections (`GET /api/inspections`). |
| `/history/$id` | `routes/history.$id.tsx` | Detailed view of a single inspection: Annotated/Interactive/Mask/Original tabs, defect breakdown, and reviewer audit trail (`GET /api/inspections/{id}`). |
| `/review` | `routes/review.tsx` | Queue for `REVIEW` or human-overridden inspections with reviewer notes (`GET /api/review-queue`, `POST /api/review/{id}`). |
| `/models` | `routes/models.tsx` | Displays active YOLO11n + NEU-DET specification, live loaded status, and all 6 defect classes (`GET /api/models`). |
| `/dataset` | `routes/dataset.tsx` | Displays verified live NEU-DET dataset image, label, split, and bounding-box counts (`GET /api/dataset`). |
| `/parts` | `routes/parts.index.tsx` | Shows active `NEU-DET` profile parameters (`320 × 320`, `0.25` threshold, `CPU`) (`GET /api/categories`). |
| `/reports` | `routes/reports.tsx` | Filterable inspection preview with direct CSV and PDF export buttons (`GET /api/reports`, `/api/reports/export/csv`, `/api/reports/export/pdf`). |
| `/analytics` | `routes/analytics.tsx` | Pass/Anomalous/Review rates, category chart, and reason-code frequency chart (`GET /api/dashboard`, `/api/inspections`). |
| `/system-health` | `routes/system-health.tsx` | Backend, YOLO model, SQLite status cards, and CPU/Memory/Disk bars (`GET /api/system-health`). |
| `/settings` | `routes/settings.tsx` | Active user session details and read-only YOLO11n inference parameters (`GET /api/categories`). |

---

## 18. SQLite Database and Inspection History

Implemented in `service/db.py` (`storage/shieldsight.db`):

- **`inspections` table:** Stores `id`, `category`, `kind`, `camera`, `operator`, `batch_id`, `created_at`, `ai_verdict` (immutable original AI verdict), `effective_verdict` (updated if a reviewer overrides it), `score`, `confidence`, `latency_ms`, `reason_codes_json`, `explanation`, `model_versions_json`, `thresholds_json`, `branch_outputs_json`, relative artifact paths (`image_rel_path`, `overlay_rel_path`, `mask_rel_path`), and `review_status`.
- **`reviews` table:** Audit log storing every human review decision (`inspection_id`, `original_verdict`, `reviewer_decision`, `reason`, `reviewer`, `created_at`).
- **`model_runs` table:** Logs model slot metadata recorded at backend startup.

---

## 19. Report Generation (CSV / PDF)

- **CSV Export (`GET /api/reports/export/csv`):** Uses Python's `csv.writer` to stream matching `inspections` rows (`id`, `timestamp`, `category`, `kind`, `ai_verdict`, `effective_verdict`, `score`, `reason_codes`, `latency_ms`, `operator`, `review_status`) with filename `shieldsight-neudet-report.csv`.
- **PDF Export (`GET /api/reports/export/pdf`):** Uses `reportlab.pdfgen.canvas` (`A4`) to generate a multi-page summary of up to 50 matching records with timestamps, verdicts, scores, reason codes, latency, and operator name (`shieldsight-neudet-report.pdf`).

---

## 20. How Frontend and Backend Communicate

1. All frontend API calls in `src/services/api.ts` use relative URLs starting with `/api` (`API_BASE = "/api"`).
2. During development, `shield-sight-quality-platform/vite.config.ts` proxies all `/api/*` requests to `http://127.0.0.1:8000` (`changeOrigin: true`), eliminating browser CORS issues.
3. Uploaded images and generated annotations are saved under `storage/inspections/<id>/` and fetched by the browser via `/api/storage/inspections/<id>/original.png` and `/api/storage/inspections/<id>/overlay.png`.
4. FastAPI also configures `CORSMiddleware(allow_origins=["*"])` for direct API testing.

---

## 21. Complete Installation Instructions

### Prerequisites
- Windows 10/11
- Python `3.10+` (verified in this project with Python `3.14.5`)
- Node.js `18+` (verified with Node `v24.22.1`)

### Backend Setup (Fresh Terminal)
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

### Frontend Setup (Fresh Terminal)
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main\shield-sight-quality-platform
npm.cmd install
```

*(Note: Use `npm.cmd` in PowerShell if script execution policy blocks `npm.ps1`.)*

---

## 22. Exact Commands to Start Backend and Frontend (Windows PowerShell)

**Terminal 1 — Start FastAPI Backend (port `8000`):**
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main
.\.venv\Scripts\python.exe -m uvicorn service.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Start React + Vite Frontend (port `5173`):**
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main\shield-sight-quality-platform
npm.cmd run dev
```

Open **`http://localhost:5173`** in your browser.

---

## 23. How to Upload and Test an Image

1. On the Login screen (`http://localhost:5173`), keep the default credentials and click **Enter Inspection Console** (redirects to `/live`).
2. Click **Upload Image** (or drag and drop an image onto the canvas) and select a steel surface image—for example:
   `Sheet-Metal-Detection\model\NEU-DET-Project\NEU-DET-YOLO\images\test\patches_50.jpg`
3. Click **Inspect Image**.
4. Verify:
   - **Original Image** and **Annotated Prediction (YOLO11n)** render side by side.
   - **Inspection Verdict** shows `ANOMALOUS` (if defects detected) or `NORMAL` (if clean).
   - **Defect detection** lists each detected class, confidence percentage, and pixel/normalized bounding box.
5. Check **Inspection History** (`/history`), **Dashboard** (`/dashboard`), and **Reports & Export** (`/reports`) to confirm the record was persisted to SQLite.

---

## 24. Troubleshooting Common Errors

- **`npm : File ... npm.ps1 cannot be loaded because running scripts is disabled`:** Run `npm.cmd` instead of `npm` in PowerShell (e.g., `npm.cmd run dev`, `npm.cmd run build`).
- **Frontend shows `API offline` or `500` / network error:** Ensure Terminal 1 is running `uvicorn service.main:app --host 127.0.0.1 --port 8000` before inspecting images.
- **`YOLO weights not loaded` / `Model not loaded`:** Confirm `Sheet-Metal-Detection/model/NEU-DET-Project/runs/yolo11n_neu_det/weights/best.pt` exists, or set the `NEU_DET_PROJECT_DIR` environment variable to point to `NEU-DET-Project`.
- **`python` opens Microsoft Store instead of Python:** Use the Python Launcher `py` or the explicit virtual environment interpreter `.\.venv\Scripts\python.exe`.
- **Port `8000` or `5173` already in use:** Stop the old process or run Uvicorn on a matching port (update `vite.config.ts` proxy if changing port `8000`).

---

## 25. Current Limitations and Future Improvements

### Real Implemented Features vs. Demo / Limited Features
- **Real (Live Backend + Model):** YOLO11n image inference (`best.pt`), bounding-box/confidence extraction, annotated image generation (`result.plot()`), SQLite inspection/review persistence, live NEU-DET dataset scanning, CSV/PDF exports, and host system telemetry.
- **Demo / Limited:**
  - **Authentication (`/`) & Roles:** Uses client-side `localStorage` (`src/lib/session.tsx`) with no password verification or JWT backend auth.
  - **Camera Input:** Uses browser `navigator.mediaDevices.getUserMedia` (standard webcam) rather than an industrial GigE/GenICam factory camera SDK.
  - **Clean-Steel (`NORMAL`) Precision:** The NEU-DET dataset consists of defective steel surface samples (`1,439` images, all containing defect boxes); no defect-free steel training class was included, and `crazing` has lower test recall (`0.271`, mAP@50 `0.320`) compared to `patches` (`0.919`) and `scratches` (`0.920`).
  - **Settings & Categories Pages:** Configuration values are read-only in the UI (backed by YAML files in `configs/`).
  - **Deployment Files:** `docker-compose.yml` and `Dockerfile.api` contain older container layout references and are not used for the local Windows setup.

### Future Improvements
1. Collect defect-free steel surface images and more `crazing` / `rolled-in_scale` samples to improve precision/recall and reduce false alarms on clean metal.
2. Add a confidence threshold slider in Live Inspection (`conf` parameter) wired to `POST /api/inspect`.
3. Add server-side user authentication and role enforcement if deployed on a shared factory network.
4. Integrate an industrial area-scan camera trigger SDK for automated conveyor-line capture.
