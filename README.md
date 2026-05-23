# FYP: Temporal Network Analysis for Understanding Student Collaboration Over Time

## Student attribution

| Role | Name | Roll No | Project title |
|---|---|---|---|

| Primary | AHMAD SAJJAD | `F22BINFT1M01253` | Temporal Network Analysis for Understanding Student Collaboration Over Time |

Section: Fall 2025 BSIT (8th semester) FYP project.


This Python-first FYP translates Chapter 17 into a temporal-network project using the original DLT1 interaction data, daily edge-spell summaries, expertise mixing, and a manual time-window explorer.

## Run Instructions

### Windows one-step launcher

From PowerShell:

```powershell
.\run\run_project.ps1
```

This is the recommended launcher on Windows. It generates the backend artifacts when needed, starts the FastAPI backend, serves the frontend, and opens the dashboard in a browser.

Optional switches:

- `-SkipPipeline` uses the existing generated artifacts.
- `-NoBrowser` starts the servers without opening a browser window.

If you prefer double-click launchers, use `run\run_project.bat`.

### Linux / macOS manual run

This workspace is configured with Python and a local virtual environment. From the project root:

```bash
cd /project
```

Install the Python packages used by the backend:

```bash
.venv/bin/python -m pip install fastapi "uvicorn[standard]" pydantic pandas numpy networkx openpyxl
```

Generate the backend outputs:

```bash
.venv/bin/python backend/run_temporal_pipeline.py
```

Start the API server:

```bash
.venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 9517 --app-dir /location/of/project/directory/containing/backend
```

Start the frontend server in a second terminal:

```bash
.venv/bin/python -m http.server 8517 --directory /location/of/project/directory/containing/frontend
```

Open the dashboard at http://127.0.0.1:8517/frontend/index.html

### Other launchers

- `run\run_backend.ps1` or `run\run_backend.bat`: regenerate backend artifacts and start the API on Windows.
- `run\run_frontend.ps1` or `run\run_frontend.bat`: serve the frontend on Windows.
- `run\run_notebook.ps1` or `run\run_notebook.bat`: open the notebook-equivalent workflow.
