# Setup Instructions

## 1. Install Local Tooling

- Python 3.12
- Node.js 22 LTS
- Docker Desktop
- Git

## 2. Create Environment Files

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp ai-service/.env.example ai-service/.env
cp frontend/.env.example frontend/.env
```

## 3. Start Shared Services

```bash
docker compose up postgres redis qdrant
```

## 4. Install Backend Dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 5. Install AI Service Dependencies

```bash
cd ai-service
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 6. Install Frontend Dependencies

```bash
cd frontend
npm install
```

## 7. Run Services

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
npm run dev
```

