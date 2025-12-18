# AI-RCA

AI Incident Root-Cause Analyzer (RCA-as-a-Service) - A backend developer tool that demonstrates how AI can assist incident triage by automatically correlating logs and metrics into explainable, ranked root-cause hypotheses.

## Overview

AI-RCA is a FastAPI-based service that ingests observability data (logs, metrics) and produces ranked root-cause hypotheses with evidence links. The tool helps SRE/DevOps engineers reduce Mean Time to Identify (MTTI) root causes during incidents.

## Features

- **Log Clustering**: Embedding-based similarity analysis using sentence-transformers
- **Anomaly Detection**: Metric anomaly detection using scikit-learn
- **Hypothesis Generation**: AI-powered correlation and hypothesis generation
- **Evidence Linking**: Explicit links connecting hypotheses to source data
- **REST API**: FastAPI with automatic OpenAPI documentation
- **Type Safety**: Full type hints with mypy compliance

## Technology Stack

- Python 3.14+
- FastAPI (async API framework)
- SQLAlchemy 2.0 (ORM)
- Pydantic v2 (validation)
- sentence-transformers (embeddings)
- scikit-learn (anomaly detection)
- SQLite (metadata storage)
- pytest (testing)
- ruff (linting/formatting)
- mypy (type checking)

## Project Structure

```
ai-rca/
├── app/                    # Application source code
│   ├── api/               # FastAPI endpoints
│   ├── core/              # Configuration, logging, exceptions
│   ├── models/            # Pydantic request/response models
│   ├── services/          # Business logic services
│   │   ├── ml/           # ML/AI services
│   │   └── analysis/     # Analysis orchestration
│   ├── db/               # Database models and session
│   └── storage/          # File-based artifact storage
├── tests/                 # Test suite
├── docs/                  # Documentation
└── artifacts/             # Runtime artifacts (database, storage)
```

## Setup

### Prerequisites

- Python 3.14+ 
- Poetry (package manager)

**Windows Note:** If your `python` command points to an older version, use `py -3.14` to explicitly use Python 3.14:
```bash
py -3.14 --version  # Verify Python 3.14 is installed
py -3.14 -m pip install poetry  # Install Poetry for Python 3.14
```

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ai-rca
```

2. Install dependencies:
```bash
poetry install
```

3. (Optional) Set up environment variables:
```bash
# Create .env file if you want to override defaults
# The application works with default settings out of the box
```

4. Run the application:
```bash
# Option 1: Using Poetry directly
py -3.14 -m poetry run python -m app.main

# Option 2: Using uvicorn directly
py -3.14 -m poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Option 3: Activate Poetry shell first
py -3.14 -m poetry shell
python -m app.main
```

The API will be available at `http://localhost:8000`
- OpenAPI docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**Note:** Database tables are created automatically on first run. No manual initialization needed!

### Docker

```bash
docker-compose up
```

## Development

### Running Tests

First, ensure dependencies are installed:
```bash
poetry install
# or
pip install -e ".[dev]"
```

Then run tests:
```bash
py -3.14 -m poetry run pytest
py -3.14 -m poetry run pytest --cov=app --cov-report=html
py -3.14 -m poetry run pytest tests/unit/services/ml/  # Run specific test suite
```

See `tests/README.md` for more test details.

### Code Quality

```bash
ruff check .
ruff format .
mypy app
```

### Pre-commit Hooks

```bash
pre-commit install
pre-commit run --all-files
```

## API Documentation

Once the application is running, access:
- OpenAPI docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Usage

See **`USAGE_GUIDE.md`** for detailed instructions on:
- How to create incident analyses
- Understanding results (hypotheses, evidence, timeline)
- Example API calls and Python scripts
- Data format specifications
- Troubleshooting tips

## Project Status

✅ **MVP Complete** - All core features are implemented and tested!

### Completed Features
- ✅ Project structure and configuration
- ✅ Core infrastructure (config, logging, exceptions, database)
- ✅ Database models (SQLAlchemy 2.0)
- ✅ FastAPI app setup with OpenAPI docs
- ✅ Pydantic models for API
- ✅ Complete API endpoints (incidents, hypotheses, evidence, timeline, reports)
- ✅ ML/AI services (log clustering, anomaly detection)
- ✅ Hypothesis generation and ranking
- ✅ Analysis orchestration
- ✅ Artifact storage
- ✅ Background job processing
- ✅ Report generation (Markdown)
- ✅ Comprehensive test suite (81.44% coverage)

### Usage Example

```bash
# 1. Start the server
py -3.14 -m poetry run python -m app.main

# 2. Create an incident analysis (POST /incidents)
curl -X POST "http://localhost:8000/incidents" \
  -H "Content-Type: application/json" \
  -d '{
    "time_window_start": "2024-01-15T10:00:00Z",
    "time_window_end": "2024-01-15T11:00:00Z",
    "logs": [
      {"timestamp": "2024-01-15T10:05:00Z", "level": "ERROR", "message": "Database connection failed"},
      {"timestamp": "2024-01-15T10:06:00Z", "level": "ERROR", "message": "Database connection failed"}
    ],
    "metrics": [
      {"timestamp": "2024-01-15T10:05:00Z", "metric_name": "db_connections", "value": 5.0},
      {"timestamp": "2024-01-15T10:06:00Z", "metric_name": "db_connections", "value": 2.0}
    ]
  }'

# 3. Check status (GET /incidents/{id})
curl "http://localhost:8000/incidents/1"

# 4. Get hypotheses (GET /incidents/{id}/hypotheses)
curl "http://localhost:8000/incidents/1/hypotheses"

# 5. Get report (GET /incidents/{id}/report)
curl "http://localhost:8000/incidents/1/report"
```