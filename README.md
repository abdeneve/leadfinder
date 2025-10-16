# Leadfinder Project

## Frontend
1. `cd frontend`
2. Generate the application: `npx create-next-app@latest .`
3. Run the dev server: `npm run dev`

## Backend
1. `cd backend`
2. Create a virtual environment: `python -m venv .venv`
3. Activate the environment and install dependencies: `.\.venv\Scripts\activate` followed by `pip install -r requirements.txt`
4. Copy the example environment file and update the secrets:
   - PowerShell: `Copy-Item .env.example .env`
   - Bash: `cp .env.example .env`
   - Then replace `replace-me` values in `.env` with your actual API keys before running the server.
5. Start the API (example with FastAPI + Uvicorn): `uvicorn main:app --reload`
