# Sheet Metal Detection and Identification

Automated steel surface defect detection and identification platform combining a **FastAPI + YOLO11n** inference backend with a **React + TypeScript + Vite** inspection console.

For full architecture, dataset verification, training metrics, API specification, and troubleshooting, see [PROJECT_DOCUMENTATION.md](./PROJECT_DOCUMENTATION.md).

## Quick Start (Windows PowerShell)

### 1. Start the FastAPI Backend
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main
.\.venv\Scripts\python.exe -m uvicorn service.main:app --host 127.0.0.1 --port 8000
```

### 2. Start the Frontend Console
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main\shield-sight-quality-platform
npm.cmd run dev
```

Open `http://localhost:5173` — `/api/*` requests proxy automatically to `http://127.0.0.1:8000`.

## Tests
```powershell
cd Sheet-Metal-Detection\application\Defect_detection_EDI-main
.\.venv\Scripts\python.exe -m pytest tests\test_phase7_api.py -v
```
