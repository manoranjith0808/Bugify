# Bugify

Bugify is an AI-assisted bug and issue tracker. Testers report problems in chat, a triage agent collects reproduction details and recommends a severity and owner, a lead approves drafts, developers move approved bugs through delivery states, and the notification agent tells the original tester when a fix is marked complete.

## Architecture

```mermaid
flowchart LR
  F[React frontend] -->|REST + JWT| B[FastAPI backend]
  B -->|pymongo| M[(MongoDB Atlas)]
  B --> A[Triage and notification agents]
  A --> L[Gemini or Anthropic]
  A --> E[Local embeddings fallback]
```

The core flow is: chat -> preprocess -> duplicate search -> follow-up questions -> recommendation -> lead approval -> developer status updates -> fixed notification.

## Windows setup

### Backend

```powershell
cd c:\Users\HP\OneDrive\Desktop\Bugify\bugify\backend
copy .env.example .env
C:/Users/HP/AppData/Local/Programs/Python/Python311/python.exe -m pip install -r requirements.txt
C:/Users/HP/AppData/Local/Programs/Python/Python311/python.exe -m uvicorn app.main:app --reload --port 8000
```

Set `MONGODB_URI=mongomock://` only for an isolated local demo. On startup, mongomock mode automatically seeds users and sample bugs. Set `JWT_SECRET` to a strong local value. For MongoDB Atlas, set `MONGODB_URI` to the Atlas connection string and run:

```powershell
C:/Users/HP/AppData/Local/Programs/Python/Python311/python.exe seed.py
```

### Frontend

```powershell
cd c:\Users\HP\OneDrive\Desktop\Bugify\bugify\frontend
copy .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`.

## Demo accounts

All demo accounts use `Passw0rd!`:

- `tester@bugify.com` - tester
- `dev@bugify.com` - developer
- `dev2@bugify.com` - second developer
- `lead@bugify.com` - triage lead

## Demo script

1. Sign in as the tester and open Report bug.
2. Submit `Checkout page fails after clicking Pay.`
3. Answer the grouped follow-up with steps, Chrome/Windows, the expected result, and `500 payment declined`.
4. Sign in as the lead and approve the resulting review draft.
5. Sign in as a developer and open Dashboard. Start the bug, then mark it fixed.
6. Sign back in as the tester and open Notifications.
7. Submit `Payment fails on Pay click at checkout.` to link a near-identical duplicate.

## MongoDB Atlas setup

1. Create a free Atlas cluster.
2. Add your IP address under Network Access.
3. Create a database user.
4. Copy the connection string and set `MONGODB_URI` in backend `.env`.
5. Set `DB_NAME=bugify` and run `seed.py`.

## LLM configuration

`LLM_PROVIDER=gemini` uses the real Gemini API and requires `LLM_API_KEY`. Set `LLM_PROVIDER=gemini` or `LLM_PROVIDER=anthropic` with `LLM_API_KEY` and `LLM_MODEL` for provider use. Gemini embeddings are used only for Gemini mode; any provider or embedding failure falls back to local TF-IDF hashing and cosine comparison.

## Tests

```powershell
cd c:\Users\HP\OneDrive\Desktop\Bugify\bugify\backend
C:/Users/HP/AppData/Local/Programs/Python/Python311/python.exe -m pytest -q
```

The tests use `mongomock` and controlled test doubles at provider boundaries; production chat and embeddings use real configured providers. Coverage includes transitions, RBAC, duplicate detection, incomplete and complete reports, fixed notifications, and agent draft restrictions.

## Render deployment

Use `bugify/backend/render.yaml` or configure a Render Web Service with:

- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Root directory: `bugify/backend`
- Set `MONGODB_URI`, `JWT_SECRET`, `LLM_PROVIDER`, and `FRONTEND_URL`

The backend free-tier instance may cold start after inactivity.

## Vercel deployment

Set `VITE_API_URL` to the Render backend URL. Deploy `bugify/frontend`; `vercel.json` provides SPA routing.

## Requirement coverage

- JWT and bcrypt authentication: implemented in `security.py` and `auth.py`.
- Lifecycle and role enforcement: implemented in `rules.py`, route dependencies, and Pydantic models.
- Triage session and bounded loop: implemented in `triage_agent.py` with a six-step limit and two follow-up rounds.
- Duplicate detection: implemented with embeddings and cosine ranking plus an LLM duplicate judgment.
- Lead review: approve, edit, reject, and reassign endpoints are exposed with lead-only dependencies.
- Developer workflow: start and fixed transitions trigger the notification agent.
- Audit trail: bug and agent actions write to `activity`.
- Deployment: Render, Vercel, and Atlas configuration files and instructions are included.

## AI tools usage

- Planning: GitHub Copilot
- Backend and frontend implementation: GitHub Copilot
- Verification: pytest and Vite build
- Demo LLM: Gemini when configured

## Limitations and future scope

- The duplicate scan is an in-process cosine scan suitable for a small dataset; production scale should use Atlas Vector Search.
- Mock mode is deterministic, while real LLM providers must receive a configured model name.
- Notifications are in MongoDB and are not pushed by email or WebSocket.
- A real deployment should rotate JWT secrets and restrict Atlas network access to deployment environments.
