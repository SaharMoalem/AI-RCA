# Test Suite

This directory contains the test suite for AI-RCA.

## Running Tests

Run all tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=app --cov-report=html
```

Run specific test file:
```bash
pytest tests/unit/services/ml/test_log_clustering.py
```

Run specific test:
```bash
pytest tests/unit/services/ml/test_log_clustering.py::test_cluster_logs_basic
```

## Test Structure

- `conftest.py` - Shared fixtures and test configuration
- `unit/` - Unit tests for individual components
  - `services/ml/` - ML service tests
  - `test_storage_manager.py` - Storage manager tests
- `integration/` - Integration tests for API workflows

## Test Coverage

Current test coverage includes:
- ✅ Embedding service (basic functionality)
- ✅ Log clustering service (basic functionality)
- ✅ Anomaly detection service (basic functionality)
- ✅ Storage manager (save/load operations)
- ✅ API endpoints (health check, create/get incident)

## Notes

- Tests use in-memory SQLite database for isolation
- ML service tests use actual models (may be slow on first run due to model download)
- Some tests require actual ML models to be downloaded (sentence-transformers)



