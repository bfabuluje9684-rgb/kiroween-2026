# FrankySense

A game with a Flask backend (`backend/`) and a React + Vite frontend (`frontend/`).

## Prerequisites

- Python 3.11+
- Node 18+

## Local development

### 1. Backend

From `backend/`:

1. Create a `.env` file (see `.env.example`):

   ```
   AI_API_KEY=your_api_key_here
   AI_API_URL=https://api.anthropic.com/v1/messages
   AI_MODEL=claude-haiku-5-5
   ```

   If `AI_API_KEY` is missing, the backend starts in bank-only mode and draws every question from the built-in question bank. A warning is printed to stderr.

2. Install dependencies:

   ```
   pip install -r requirements.txt
   ```

3. Set `DEV_ORIGIN` so the browser may call the API from the React dev server. This enables CORS for that single origin:

   ```
   # PowerShell
   $env:DEV_ORIGIN = "http://localhost:5173"
   # bash
   export DEV_ORIGIN=http://localhost:5173
   ```

   Setting `DEV_ORIGIN` also disables the production static-file routes, so Flask serves only the API.

4. Start the Flask dev server on port 5000:

   ```
   flask --app "app:create_app" run --port 5000
   ```

### 2. Frontend

From `frontend/`:

1. Create `frontend/.env.local` (see `.env.example`):

   ```
   VITE_API_BASE_URL=http://localhost:5000
   ```

2. Install dependencies and start the dev server (default `http://localhost:5173`):

   ```
   npm install
   npm run dev
   ```

Run the two servers in separate terminals.

## Production build

From `frontend/`:

```
npm install
npm run build:prod
```

`build:prod` runs `vite build` and then copies `frontend/dist/` into `backend/static/`. Flask serves that directory, so the whole game is available from one URL. Do not set `DEV_ORIGIN` in production.

Then start the server from `backend/`:

```
gunicorn --workers 1 --threads 8 'app:create_app()'
```

### Single-worker requirement

Always run gunicorn with `--workers 1`. Sessions and rate-limit counters are held in process memory. With more than one worker, each worker would have its own copy, so a session created in one worker would not be found by another. Use `--threads` to scale concurrency instead.

When running behind a reverse proxy, the app trusts one `X-Forwarded-For` hop to identify the visitor IP for rate limiting.

## Running tests

From `backend/`:

```
pytest tests/
```
