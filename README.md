# FYP: Temporal Network Analysis for Understanding Student Collaboration Over Time

## Student attribution

| Role | Name | Roll No | Project title |
|---|---|---|---|

| Primary | AHMAD SAJJAD | `F22BINFT1M01253` | Temporal Network Analysis for Understanding Student Collaboration Over Time |

Section: Fall 2025 BSIT (8th semester) FYP project.


This Python-first FYP translates Chapter 17 into a temporal-network project using the original DLT1 interaction data, daily edge-spell summaries, expertise mixing, and a manual time-window explorer.

## Quick Start (After Initial Setup)

Once everything is installed, run this from PowerShell in the project directory:

```powershell
# Terminal 1: Start backend (generates data pipeline + API server on port 9517)
python -m uvicorn backend.api:app --host 127.0.0.1 --port 9517

# Terminal 2: Start frontend (HTTP server on port 8517)
python -m http.server 8517
```

Then open your browser to: **http://127.0.0.1:8517/frontend/index.html**

## Setup Instructions (One-Time)

### Step 1: Install Python

1. Download Python 3.9+ from [python.org/downloads](https://www.python.org/downloads/)
2. **Important**: During installation, check ✓ **"Add Python to PATH"**
3. Verify installation by running in PowerShell:
   ```powershell
   python --version
   ```

### Step 2: Enable PowerShell Scripts (Windows)

Run this in PowerShell as Administrator:

```powershell
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope CurrentUser -Force
```

### Step 3: Install Dependencies

From the project directory, run:

```powershell
python -m pip install fastapi uvicorn pydantic pandas numpy networkx openpyxl scikit-learn joblib
```

### Step 4: Generate Backend Data

Run once to create the initial data pipeline outputs:

```powershell
python backend/run_temporal_pipeline.py
```

This creates `outputs/backend/dashboard.json` and supporting CSV files.

## Run Instructions

### Windows - Automated (One-Step Launcher)

From PowerShell:

```powershell
.\run\run_project.ps1
```

This automatically:
- Generates backend artifacts (if missing)
- Starts the FastAPI backend on port 9517
- Starts the frontend server on port 8517
- Opens the dashboard in your default browser

Optional switches:
- `-SkipPipeline` — Uses existing data (skips regeneration)
- `-NoBrowser` — Starts servers without opening browser

For double-click execution, use `run\run_project.bat`

### Windows - Manual (Two Terminals)

**Terminal 1 - Backend:**
```powershell
python -m uvicorn backend.api:app --host 127.0.0.1 --port 9517
```

**Terminal 2 - Frontend:**
```powershell
python -m http.server 8517
```

Then navigate to: http://127.0.0.1:8517/frontend/index.html

### Linux / macOS

From the project root:

```bash
# Install dependencies (one-time)
python -m pip install fastapi uvicorn pydantic pandas numpy networkx openpyxl scikit-learn joblib

# Generate backend data (one-time)
python backend/run_temporal_pipeline.py

# Terminal 1: Start backend
python -m uvicorn backend.api:app --host 127.0.0.1 --port 9517

# Terminal 2: Start frontend
python -m http.server 8517
```

Open dashboard: http://127.0.0.1:8517/frontend/index.html

### Alternative Scripts

- `run\run_backend.ps1` — Regenerate backend artifacts + start API server only
- `run\run_frontend.ps1` — Start frontend server only  
- `run\run_pipeline.ps1` — Run data pipeline only
- `run\run_notebook.ps1` — Open the notebook-equivalent workflow

## Troubleshooting

**"Python was not found"**
- Install Python from [python.org](https://www.python.org/downloads/)
- Ensure "Add Python to PATH" is checked during installation

**"File cannot be loaded because running scripts is disabled"**
- Run: `Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope CurrentUser -Force`

**"ModuleNotFoundError"**
- Run: `python -m pip install fastapi uvicorn pydantic pandas numpy networkx openpyxl scikit-learn joblib`

**"dashboard.json missing"**
- Run: `python backend/run_temporal_pipeline.py`

**Dashboard shows "Output missing"**
- Ensure backend is running on port 9517
- Refresh the page or regenerate with `python backend/run_temporal_pipeline.py`
