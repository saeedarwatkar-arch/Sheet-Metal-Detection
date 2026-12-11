# Sheet Metal Detection and Identification

An automated visual surface inspection system for steel and sheet-metal components. It integrates a trained **YOLO11n** object detection model (trained on the **NEU-DET** steel surface defect dataset) with a **FastAPI** inference backend, **SQLite** persistence, and a **React + TypeScript + Vite** industrial dashboard.

---

## Features

- **Live Steel Surface Inspection (`/live`):** Drag-and-drop or upload steel surface images (or capture via browser webcam), run YOLO11n inference on CPU, and view **Original** and **YOLO-Annotated** images side by side with interactive bounding-box overlays.
- **Multi-Defect Detection & Verdict:** Detects multiple defects per image, reporting exact defect class names, confidence scores, normalized and pixel bounding boxes, and an automatic `NORMAL` (PASS) or `ANOMALOUS` (FAIL) verdict.
- **Inspection History & Review Audit (`/history`, `/review`):** Persists every inspection, image artifact, and human reviewer override in SQLite while preserving the original AI prediction.
- **Verified Dataset & Model Telemetry (`/dataset`, `/models`, `/system-health`):** Dynamically reports verified NEU-DET dataset statistics, active YOLO11n configuration, and live host/backend health.
- **Analytics & Report Exports (`/analytics`, `/reports`):** Visualizes pass/fail rates and exports filtered inspection logs to **CSV** and **PDF**.

---

## Technologies Used

| Layer | Stack |
| :--- | :--- |
| **Model & Vision** | Ultralytics `YOLO11n`, PyTorch (CPU), TorchVision, OpenCV, Pillow, NumPy |
| **Backend API** | Python `3.10+`, FastAPI, Uvicorn, Pydantic, SQLAlchemy, SQLite, ReportLab |
| **Frontend UI** | React 19, TypeScript, Vite 6, Tailwind CSS v4, TanStack Router, TanStack Query, shadcn/ui, Recharts |

---

## Project Structure

```text
Sheet-Metal-Detection/
├── .gitignore
├── README.md
├── application/
│   └── Defect_detection_EDI-main/
│       ├── configs/                       # YAML model & threshold configs (NEU-DET)
│       ├── inspector/                     # ModelRegistry, YOLO11n plugin, PASS/FAIL rules
│       ├── service/                       # FastAPI endpoints, pipeline, SQLite ORM
│       ├── tests/                         # End-to-end API & model tests
│       ├── shield-sight-quality-platform/ # React + TypeScript + Vite frontend
│       ├── PROJECT_DOCUMENTATION.md       # Detailed 25-section technical documentation
│       ├── pyproject.toml
│       └── requirements.txt
└── model/
    └── NEU-DET-Project/
        ├── NEU-DET-YOLO/
        │   └── data.yaml                  # Class & split definition (images/labels excluded from Git)
        ├── runs/
        │   └── yolo11n_neu_det/
        │       ├── args.yaml              # Training hyperparameters
        │       ├── results.csv            # Per-epoch training & validation metrics
        │       └── weights/best.pt        # Trained YOLO11n weights (5.18 MiB)
        ├── neu_det_preparation.ipynb      # Dataset conversion, training & test evaluation notebook
        ├── testing.ipynb                  # Standalone inference verification notebook
        └── app.py                         # Legacy standalone Streamlit demo
```

---

## Dataset and Six Defect Classes

The model was trained on the **NEU-DET** steel surface defect dataset converted to YOLO format (`200 × 200` images, normalized bounding boxes):

- **Verified Dataset Totals (local disk):** `1,439` images, `1,439` `.txt` label files, `3,332` bounding boxes (`0` missing pairs).
- **Splits:** `1,151` Train (`2,647` boxes) / `143` Validation (`330` boxes) / `145` Test (`355` boxes).
- *(Note: Raw dataset images/labels are excluded from Git via `.gitignore` due to repository size; `data.yaml` is included. Also note that `train/patches_101.jpg` and `test/patches_105.jpg` are an identical image pair in the local source split.)*

| Class ID | Class Name | Description |
| :---: | :--- | :--- |
| `0` | `crazing` | Fine network of surface micro-cracks |
| `1` | `inclusion` | Non-metallic impurities embedded in steel |
| `2` | `patches` | Irregular discoloured surface patches |
| `3` | `pitted_surface` | Localized surface pits / corrosion cavities |
| `4` | `rolled-in_scale` | Oxide scale rolled into the sheet surface |
| `5` | `scratches` | Linear surface abrasions / score marks |

---

## Model Details

- **Architecture:** `YOLO11n` (100 layers fused, `2,583,322` parameters, `6.4` GFLOPs)
- **Weights File:** `model/NEU-DET-Project/runs/yolo11n_neu_det/weights/best.pt` (`5.18 MiB`)
- **Inference Configuration:** `imgsz = 320` (`320 × 320`), `conf = 0.25`, `device = "cpu"`
- **Training Configuration (`args.yaml`):** `40` epochs, batch `8`, `AdamW` (`lr0=0.001`), seed `42`
- **Epoch 40 Validation Metrics (`results.csv`):** Precision `0.6785`, Recall `0.6890`, mAP@50 `0.7702`, mAP@50-95 `0.4411`
- **Test-Split Evaluation (`145` images, `355` instances):** Precision `0.5996`, Recall `0.7257`, mAP@50 `0.7310`, mAP@50-95 `0.3866`

---

## Installation and Execution Instructions

### 1. Backend Setup (Windows PowerShell)
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

### 2. Frontend Setup
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main\shield-sight-quality-platform
npm.cmd install
```

### 3. Run the Application
**Terminal 1 — FastAPI Backend (port `8000`):**
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main
.\.venv\Scripts\python.exe -m uvicorn service.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — React + Vite Frontend (port `5173`):**
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main\shield-sight-quality-platform
npm.cmd run dev
```

Open **`http://localhost:5173`** in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

For full step-by-step documentation, see [PROJECT_DOCUMENTATION.md](./application/Defect_detection_EDI-main/PROJECT_DOCUMENTATION.md).

---

## API Details

| Endpoint | Method | Purpose |
| :--- | :---: | :--- |
| `/api/health` | `GET` | Liveness check |
| `/api/system-health` | `GET` | Model loaded status, SQLite status, and host CPU/RAM/disk usage |
| `/api/inspect` | `POST` | Multipart image upload; runs `YOLO11n` and returns verdict, boxes, confidences, and URLs |
| `/api/inspections` | `GET` | List/filter persisted inspections from SQLite |
| `/api/inspections/{id}` | `GET` | Get a single inspection and its reviewer audit trail |
| `/api/review/{id}` | `POST` | Submit human review (`NORMAL`, `ANOMALOUS`, `REINSPECT`) |
| `/api/models` | `GET` | Active `YOLO11n` model registry status |
| `/api/dataset` | `GET` | Verified NEU-DET dataset split and class counts |
| `/api/dashboard` | `GET` | Aggregated KPIs and recent inspections |
| `/api/reports/export/csv` | `GET` | Export filtered inspection report as CSV |
| `/api/reports/export/pdf` | `GET` | Export filtered inspection report as PDF |
| `/api/storage/{rel_path}` | `GET` | Serve stored original and YOLO-annotated images |

---

## Limitations and Future Scope

### Current Limitations
- **Demo Authentication:** Login (`src/lib/session.tsx`) uses client-side `localStorage` without backend password verification or JWT tokens.
- **No Defect-Free Training Class:** NEU-DET contains only defective steel samples; clean metal images rely on confidence thresholding (`conf >= 0.25`).
- **Class Balance / Recall Variance:** `crazing` has lower test mAP@50 (`0.320`) than `scratches` (`0.920`) and `patches` (`0.919`).
- **Browser Webcam Only:** Camera capture uses browser `getUserMedia` rather than an industrial camera SDK.

### Future Scope
- Add defect-free steel surface images and additional `crazing` / `rolled-in_scale` samples to improve precision and recall.
- Expose adjustable confidence thresholds in the Live Inspection UI.
- Add server-side user authentication and industrial line-scan/area-scan camera integration.
