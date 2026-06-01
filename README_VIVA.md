# Viva Prep: Temporal Network Analysis (Project Summary & Q&A)

This file helps you explain the project for your FYP viva. It summarizes the purpose, how the system works in plain language, key concepts, and common viva-style questions with short answers and talking points.

**Project one-line:** Reconstructs temporal interactions from DLT1 classroom data to produce daily/weekly network snapshots and an interactive time-window explorer.

**High-level components**
- Backend data pipeline and dashboard generator: [backend/run_temporal_pipeline.py](backend/run_temporal_pipeline.py)
- Backend API for manual temporal queries: [backend/api.py](backend/api.py)
- Frontend dashboard and explorer: [frontend/index.html](frontend/index.html) and [frontend/js/app.js](frontend/js/app.js)
- Raw and processed data: `data/raw` and `data/processed` (see project structure)
- Convenience run scripts: `run/` (PowerShell and .bat launchers)

How it works (simple)
- Input: raw node and edge CSVs (DLT1 Nodes/Edgelist).
- Pipeline groups messages into "edge spells" (interactions in the same discussion), converts timestamps to day offsets, and computes daily snapshots for an "active node" subset.
- Metrics computed per day: active edges, total weight, density, reciprocity, degree centralization, formations/dissolutions, and node-level centralities (PageRank, betweenness).
- Output: `outputs/backend/dashboard.json` (used by the frontend) and CSV summaries in `outputs/backend`.

How to run locally (quick)

PowerShell (recommended on Windows):

```powershell
# Generate pipeline outputs (one-time)
python backend/run_temporal_pipeline.py

# Start backend API (port 9517)
python -m uvicorn backend.api:app --host 127.0.0.1 --port 9517

# Start frontend (static server on port 8517)
python -m http.server 8517

# Open: http://127.0.0.1:8517/frontend/index.html
```

Or use the project launcher:

```powershell
.\run\run_project.ps1
```

Key concepts (short, say these in viva)
- Temporal edge / edge spell: a contiguous interaction between two actors within the same discussion; represented with start_day and end_day.
- Daily snapshot: the network formed by edges active on a given day (edge spells overlapping that day).
- Active nodes: a filtered subset of nodes with activity above a threshold (used to keep visualizations readable).
- Density: fraction of possible edges that exist on a snapshot; measures how connected the network is.
- Reciprocity: fraction of edges that are mutual (A→B and B→A) on the snapshot.
- Degree centralization: how unequal node degrees are across the network (0 = equal, 1 = star-like).
- Mixing / expertise mixing: counts of interactions between pairs of expertise levels (e.g., Student → Expert).
- PageRank & Betweenness: global centrality measures for ranking important actors.
- BFS reachability: how many nodes are reachable from a focal node within the snapshot's adjacency.

-Basics (very short answers)

- What is a `node`?
	- Answer: An actor in the network (a user/participant), identified by `uid`.

- What is an `edge`?
	- Answer: A directed interaction from one node to another (sender → receiver).

- What is a `timestamp` here?
	- Answer: The message time; parsed and converted to a day offset for temporal grouping.

- What is `discussion_title` used for?
	- Answer: Groups messages into the same conversation so we can form edge spells.

- What is a CSV/JSON in this project?
	- Answer: CSV stores raw/processed tables; JSON (`dashboard.json`) stores dashboard payload for the frontend.

- What are "backend" and "frontend"?
	- Answer: Backend runs the pipeline and API (Python); frontend is the static dashboard (HTML/JS).

Viva-style questions (short answers + talking points)

1) What is the main goal of this project?
- Answer: To extract and analyze temporal interaction patterns from classroom discussion logs and provide daily/weekly summaries plus an interactive explorer.
- Talk: Explain educational motivation (understand collaboration patterns), and that this is a Chapter 17 translation into code and dashboard.

2) What data sources are used?
- Answer: `DLT1 Nodes.csv` and `DLT1 Edgelist.csv` in `data/raw`.
- Talk: Nodes have roles/experience; edges include sender, receiver, timestamp and discussion title.

3) What is an "edge spell" and why use it?
- Answer: An edge spell aggregates interactions in the same discussion into a start and end day span.
- Talk: It captures prolonged interactions and lets us treat discussions as temporal intervals rather than isolated messages.

4) How are daily snapshots built?
- Answer: For each day, include edges whose spell interval covers that day; aggregate weights and compute metrics.
- Talk: Filtering to active nodes keeps snapshots manageable and consistent with the chapter method.

5) What metrics are computed per day?
- Answer: active edges, total weight, density, reciprocity, degree centralization, formations/dissolutions, top node and degree.
- Talk: Mention node-level metrics (degree, in/out, PageRank, betweenness) saved separately.

6) How is degree centralization calculated?
- Answer: Uses the standard Freeman centralization formula: sum(max_degree - degree_i) divided by (n-1)(n-2).
- Talk: Emphasize what high values mean (one or few hubs) and low values (uniform degree).

7) What does mixing tell us?
- Answer: Counts of interactions between expertise-level pairs (e.g., Expert → Student). It shows cross-level communication patterns.

8) How does the manual time-window explorer work?
- Answer: Frontend POSTs a small payload (startDay, endDay, focalNode, minDegree) to the FastAPI `/predict` endpoint; backend filters edge spells and returns counts, qualifying nodes, BFS reachability, and top mixing patterns.

9) How does the frontend obtain data?
- Answer: It loads `outputs/backend/dashboard.json` for the main dashboard and calls the backend API for manual queries.

10) What dependencies are required?
- Answer: Python 3.9+, libraries: `fastapi`, `uvicorn`, `pydantic`, `pandas`, `numpy`, `networkx`, `openpyxl`, `scikit-learn`, `joblib`.

11) How to reproduce results from scratch?
- Answer: Run `python backend/run_temporal_pipeline.py` to generate `dashboard.json`, then start the backend and frontend servers and open the dashboard.

12) What are limitations of the current implementation?
- Answer: Filtering to active nodes discards low-activity actors; timestamp parsing assumes a fixed format; scalability is limited by in-memory Pandas/NetworkX processing.
- Talk: Propose improvements like streaming processing, database-backed storage, or sampling for larger datasets.

13) How are missing or malformed timestamps handled?
- Answer: The pipeline uses a fixed `pd.to_datetime(..., format="%m/%d/%y %H:%M")`; malformed timestamps may raise errors—these should be cleaned or the parser made permissive.

14) Why use PageRank and Betweenness?
- Answer: PageRank captures influence in terms of link structure; betweenness finds nodes that bridge paths (control information flow).

15) What is reciprocity useful for?
- Answer: Measures mutual exchange; in classroom settings, high reciprocity may indicate back-and-forth discussion rather than broadcast.

16) How are "formations" and "dissolutions" computed?
- Answer: Count of edge-spell start_day equal to the day (formation) and end_day equal to the day (dissolution).

17) How would you extend this project?
- Answer: Add temporal community detection, time-aware centrality metrics, scalable graph backend (GraphFrames/Neo4j), or an authentication layer.

18) What is the role of `run/` scripts?
- Answer: Convenience launchers that generate data, start servers and optionally open the browser automatically.

19) How do you validate that outputs are correct?
- Answer: Spot-check CSV outputs (e.g., `outputs/backend/daily_metrics.csv`), compare counts to raw data, and test manual queries against known windows.

20) If asked about computational complexity, what do you say?
- Answer: Key steps are grouping (O(n) over messages) and graph operations (NetworkX centralities can be O(n*m) depending on metric). For large graphs, complexity becomes a concern and needs optimization.

Practice tips
- Memorize the project one-line and the dataflow (raw → spells → daily snapshots → metrics → dashboard).
- Practice explaining 5 questions: goal, data, edge spell, daily snapshot, manual explorer — these show you understand the whole pipeline.

If you want, I can now:
- Merge this into the main `README.md` or replace it. 
- Generate a short one-page handout (PDF/printable) for viva.

Good luck — tell me which next step you want (merge README, make a handout, or run tests locally). 
