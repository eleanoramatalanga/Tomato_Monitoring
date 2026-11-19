# TomatoGuard backend (Phase 4a)

Run these in a terminal opened in this `backend` folder.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try every endpoint.
The database is created automatically as `tomatoguard.db`; delete that file to start fresh.

In a second terminal, feed it simulated readings:

```
.venv\Scripts\python simulate.py --scenario normal_storage --interval 5 --count 12
```
