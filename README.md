# Meetora

Meetora is an AI-assisted hiring and interview workspace for managing job posts, applications, candidate reviews, and scheduled Google Meet interviews.

The project combines a React hiring dashboard, a FastAPI backend, PostgreSQL storage, Google OAuth, AI model routing, and an automated Google Meet bot.

## Features

- Google OAuth sign-in and authenticated HR sessions
- Company profile and job post management
- Public job pages and candidate application forms
- Resume upload, parsing, and application tracking
- Candidate status changes and hiring events
- Scheduled interviews with Google Meet links
- Automated Meet bot for joining, caption capture, audio, and transcripts
- AI-assisted before-interview and post-interview analysis
- Gemini and Groq model routing through LiteLLM
- Gmail integration for candidate communication

## Technology Stack

### Frontend

- React 19
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- Lucide React
- Base UI

### Backend

- Python 3.12+
- FastAPI
- SQLAlchemy and Alembic
- PostgreSQL
- LangChain and LangGraph
- LiteLLM
- Gemini and Groq
- APScheduler
- Playwright
- Google OAuth and Gmail APIs

## Project Structure

```text
Meet-automation/
├── backend/
│   ├── server.py
│   ├── src/
│   │   ├── auth_module/
│   │   ├── ai_module/
│   │   ├── hr_module/
│   │   ├── db/
│   │   ├── litellm_config/
│   │   └── meet-bot/
│   └── migrations/
└── frondend/
    └── my-app/
        ├── src/
        └── package.json
```

## Prerequisites

- Python 3.12 or newer
- PostgreSQL
- Node.js 20 or newer
- npm
- Google OAuth credentials
- A Chrome or Chromium installation
- API keys for at least one supported AI provider

## Environment Configuration

Create `backend/.env` from the backend example file:

```bash
cp backend/.env.example backend/.env
```

Configure these values:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection string |
| `PORT` | Backend server port, defaulting to `8000` |
| `SECRET_KEY` | Session and JWT signing secret |
| `CLIENT_ID` | Google OAuth client ID |
| `CLIENT_SECRET` | Google OAuth client secret |
| `GOOGLE_TOKEN_ENCRYPTION_KEY` | Fernet key used to encrypt stored Google refresh tokens |
| `FRONTEND_URL` | Frontend URL used after OAuth redirects |
| `VITE_API_URL` | Frontend API base URL |
| `SARVAM_API_KEY` | Sarvam API key for supported voice features |
| `GEMINI_API_KEY1` through `GEMINI_API_KEY8` | Gemini API keys |
| `GROQ_API_KEY1` through `GROQ_API_KEY5` | Groq API keys |

Generate a Fernet key with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Your Google OAuth redirect URI should include:

```text
http://localhost:8000/auth/callback
```

Do not commit real API keys, database credentials, signing secrets, or OAuth secrets to Git.

## Local Setup

### 1. Start PostgreSQL

Create a PostgreSQL database, then set `DATABASE_URL` in `backend/.env`:

```text
postgresql+psycopg2://USER:PASSWORD@HOST/DATABASE
```

### 2. Set Up the Backend

From the project root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Apply database migrations:

```bash
alembic upgrade head
```

Start the API:

```bash
python server.py
```

The API is available at `http://localhost:8000`, with interactive documentation at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 3. Set Up the Frontend

In a second terminal:

```bash
cd frondend/my-app
npm install
npm run dev
```

Open `http://localhost:5173`.

Set `VITE_API_URL` in `frondend/my-app/.env` only if the backend is not running on `http://localhost:8000`:

```text
VITE_API_URL=http://localhost:8000
```

## Google Meet Bot

The interview scheduler checks for due events and launches the bot workflow using Playwright and Google Meet.

Install the Playwright browser if it is not already available:

```bash
cd backend
playwright install chromium
```

The scheduled Meet link must use the `https://meet.google.com` domain. Browser automation may require a graphical desktop session or display support in your environment.

## Available Frontend Commands

From `frondend/my-app`:

```bash
npm run dev      # Start the Vite development server
npm run build    # Create a production build
npm run lint     # Run Oxlint
npm run preview  # Preview the production build locally
```

## Database Commands

From `backend`:

```bash
alembic upgrade head       # Apply migrations
alembic downgrade -1       # Roll back the latest migration
alembic revision --autogenerate -m "description"
```

## API Overview

| Area | Prefix | Main responsibilities |
|---|---|---|
| Authentication | `/auth` | Google OAuth, session profile, and logout |
| HR | `/hr` | Company profile, jobs, applications, resumes, events |
| AI | `/ai_router_check` | Basic AI router health check |

Public job endpoints are exposed under `/hr/public/jobs`.

## Development Notes

- The backend starts an interview scheduler during FastAPI lifespan startup.
- The frontend expects cookie-based authentication and sends credentials with API requests.
- The backend CORS configuration allows local origins on ports `3000`, `5173`, and `8000`.
- AI provider keys are optional per key slot. Empty or missing values are excluded from the provider pool.

## Security

Before deploying publicly:

- Replace development secrets and OAuth credentials.
- Restrict CORS origins to production frontend domains.
- Use HTTPS for browser cookies and OAuth callbacks.
- Use a managed secret store instead of a checked-in `.env` file.
- Add authorization and rate-limiting rules to public application endpoints.
- Review resume storage, transcript retention, and user-data deletion policies.

## License

Add a license to the repository before publishing it publicly if you want to specify how others may use, modify, or distribute the project.
