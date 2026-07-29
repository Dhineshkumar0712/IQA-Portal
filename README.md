# IQA Storage API

A tiny FastAPI + PostgreSQL backend for the IQA web app. It replaces Claude's
built-in artifact storage with a real database you own and host, so the app
works no matter how `iqa-system.html` is opened — including a plain
downloaded file.

## What it does

Three JSON blobs, one row each in a `kv_store` table:

| key           | contents                                    |
|---------------|----------------------------------------------|
| `grn-items`   | all GRN line items                            |
| `reports`     | all saved inspection reports                  |
| `part-master` | saved characteristic templates per part no.   |

## Deploy it (Render — free tier, ~10 minutes, no server admin needed)

1. **Put this folder in a GitHub repo.** Create a new repo (e.g. `iqa-backend`)
   and push the contents of this `iqa-backend/` folder to it (`main.py`,
   `requirements.txt`, `render.yaml`).
2. **Sign up at [render.com](https://render.com)** (free).
3. Click **New +** → **Blueprint**, and point it at your GitHub repo.
   Render will read `render.yaml` and automatically create:
   - A free PostgreSQL database (`iqa-db`)
   - A free web service (`iqa-backend`) wired to that database via the
     `DATABASE_URL` environment variable
4. Click **Apply** / **Deploy**. Wait for the build to finish (a few minutes).
5. Once it's live, Render gives you a URL like:
   `https://iqa-backend-xxxx.onrender.com`
6. Visit `https://iqa-backend-xxxx.onrender.com/api/health` in your browser —
   you should see `{"status":"ok"}`. That confirms the backend and database
   are both working.

**Note on the free tier:** Render's free web services "spin down" after 15
minutes of no traffic and take ~30-60 seconds to wake back up on the next
request. That's fine for an internal tool used occasionally, but the very
first request after a period of inactivity will feel slow. If that matters,
upgrade the web service to a paid instance later — no code changes needed.

## Point the frontend at it

Open `iqa-system.html`, find this line near the top of the `<script>` block:

```js
const API_BASE = "https://YOUR-BACKEND-URL.onrender.com/api";
```

Replace it with your actual Render URL + `/api`, e.g.:

```js
const API_BASE = "https://iqa-backend-xxxx.onrender.com/api";
```

Save the file (or re-publish it in Claude) and reload. The "Not connected"
banner should disappear once it can reach `/api/health` successfully.

## Running it locally (optional, for testing before you deploy)

```bash
pip install -r requirements.txt
export DATABASE_URL="postgresql://user:password@localhost:5432/iqa"
uvicorn main:app --reload --port 8000
```

Then set `API_BASE` in the HTML file to `http://localhost:8000/api` while
testing.

## Locking it down later

`allow_origins=["*"]` in `main.py` currently accepts requests from any
website. That's fine to get started, but once things are working, you can
restrict it to just your published Claude artifact's origin (or wherever you
end up hosting the HTML file) by changing that line in `main.py`.
