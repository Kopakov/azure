# AI for Science Platform

A production-ready AI academic product service using multiple LLMs, built with FastAPI and Next.js.

## Technology Stack

- **Backend**: FastAPI (Python 3.10+), Azure SQL, SQLAlchemy, Redis, spaCy NLP
- **Frontend**: Next.js 15, React 19, TypeScript, TailwindCSS
- **Infrastructure**: Azure Web Apps, GitHub Actions CI/CD
- **Integrations**: Stripe payments, Clerk auth, multiple LLM APIs

## Project Structure

```
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core configuration
│   │   ├── models/         # SQLAlchemy models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utilities
│   ├── tests/              # Backend tests
│   └── requirements.txt    # Python dependencies
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── app/            # Next.js app directory
│   │   ├── components/     # React components
│   │   ├── lib/            # Utilities and configurations
│   │   └── types/          # TypeScript types
│   └── package.json        # Node.js dependencies
├── infrastructure/         # Azure infrastructure
├── load-testing/          # Load testing scripts
└── docs/                  # Documentation
```

## Quick Start

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Production Features

- ✅ Comprehensive load testing
- ✅ Production-ready error handling
- ✅ Azure infrastructure optimization
- ✅ Monitoring and alerting
- ✅ High-traffic optimization
- ✅ Security hardening
