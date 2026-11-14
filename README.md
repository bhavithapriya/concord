# concord
An AI-Driven Healthcare Data Integration and Interoperability System

## Run the backend

From the repository root, install the local packages into the project environment:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
```

Then start the API from `backend`:

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
