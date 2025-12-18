# AI-RCA Usage Guide

This guide shows you how to use the AI-RCA application to analyze incidents and get root-cause hypotheses.

## Quick Start

### 1. Start the Server

```bash
py -3.14 -m poetry run python -m app.main
```

The server will start at `http://localhost:8000`

### 2. Open API Documentation

Visit **http://localhost:8000/docs** in your browser to see the interactive API documentation (Swagger UI).

## Using the API

### Step 1: Create an Incident Analysis

Send a POST request to create a new incident analysis with your logs and metrics:

**Using cURL:**
```bash
curl -X POST "http://localhost:8000/incidents" \
  -H "Content-Type: application/json" \
  -d '{
    "time_window_start": "2024-01-15T10:00:00Z",
    "time_window_end": "2024-01-15T11:00:00Z",
    "logs": [
      {
        "timestamp": "2024-01-15T10:05:00Z",
        "level": "ERROR",
        "message": "Database connection failed: timeout after 30s"
      },
      {
        "timestamp": "2024-01-15T10:06:00Z",
        "level": "ERROR",
        "message": "Database connection failed: timeout after 30s"
      },
      {
        "timestamp": "2024-01-15T10:07:00Z",
        "level": "WARNING",
        "message": "Connection pool exhausted"
      }
    ],
    "metrics": [
      {
        "timestamp": "2024-01-15T10:05:00Z",
        "metric_name": "database_connections",
        "value": 50.0
      },
      {
        "timestamp": "2024-01-15T10:06:00Z",
        "metric_name": "database_connections",
        "value": 5.0
      },
      {
        "timestamp": "2024-01-15T10:07:00Z",
        "metric_name": "database_connections",
        "value": 2.0
      }
    ]
  }'
```

**Response:**
```json
{
  "incident_id": 1,
  "status": "pending",
  "time_window_start": "2024-01-15T10:00:00Z",
  "time_window_end": "2024-01-15T11:00:00Z",
  "created_at": "2024-01-15T12:00:00Z"
}
```

**Note the `incident_id`** - you'll need it for the next steps!

### Step 2: Check Analysis Status

The analysis runs in the background. Check the status:

```bash
curl "http://localhost:8000/incidents/1"
```

**Response:**
```json
{
  "incident_id": 1,
  "status": "processing",  // or "completed" when done
  "time_window_start": "2024-01-15T10:00:00Z",
  "time_window_end": "2024-01-15T11:00:00Z",
  "created_at": "2024-01-15T12:00:00Z",
  "updated_at": "2024-01-15T12:00:05Z"
}
```

**Status values:**
- `pending` - Analysis not started yet
- `processing` - Analysis in progress
- `completed` - Analysis finished (ready to view results)
- `failed` - Analysis encountered an error

### Step 3: Get Ranked Hypotheses

Once status is `completed`, get the ranked root-cause hypotheses:

```bash
curl "http://localhost:8000/incidents/1/hypotheses"
```

**Response:**
```json
{
  "hypotheses": [
    {
      "hypothesis_id": 1,
      "rank": 1,
      "confidence_score": 0.85,
      "description": "Database connectivity or performance issue with correlated metric anomalies: database_connections",
      "explanation": "Error cluster contains 2 similar log entries Representative log: Database connection failed: timeout after 30s Correlated with 1 metric anomaly(ies) suggesting system-level impact - database_connections: Connection pool size dropped significantly (severity: 0.80)"
    }
  ]
}
```

### Step 4: Get Evidence Links

See what evidence supports each hypothesis:

```bash
curl "http://localhost:8000/incidents/1/evidence"
```

**Response:**
```json
{
  "evidence_by_hypothesis": {
    "1": [
      {
        "evidence_link_id": 1,
        "evidence_type": "log_cluster",
        "log_cluster_id": 1,
        "metric_anomaly_id": null,
        "timeline_event_id": null,
        "relevance_score": 1.0
      },
      {
        "evidence_link_id": 2,
        "evidence_type": "metric_anomaly",
        "log_cluster_id": null,
        "metric_anomaly_id": 1,
        "timeline_event_id": null,
        "relevance_score": 1.0
      }
    ]
  }
}
```

### Step 5: Get Timeline

See the chronological sequence of events:

```bash
curl "http://localhost:8000/incidents/1/timeline"
```

**Response:**
```json
{
  "timeline": [
    {
      "timestamp": "2024-01-15T12:00:00Z",
      "event_type": "incident_created",
      "description": "Incident analysis started",
      "evidence_type": null,
      "evidence_id": null
    },
    {
      "timestamp": "2024-01-15T10:00:00Z",
      "event_type": "log_cluster",
      "description": "Log cluster detected: database_error (2 logs)",
      "evidence_type": "log_cluster",
      "evidence_id": 1
    },
    {
      "timestamp": "2024-01-15T10:05:00Z",
      "event_type": "metric_anomaly",
      "description": "Metric anomaly: database_connections - Connection pool size dropped significantly",
      "evidence_type": "metric_anomaly",
      "evidence_id": 1
    }
  ]
}
```

### Step 6: Get Full Report

Get a comprehensive Markdown report:

```bash
curl "http://localhost:8000/incidents/1/report"
```

**Response:** Markdown formatted report with:
- Executive summary
- Ranked hypotheses with confidence scores
- Supporting evidence
- Timeline analysis
- Recommendations

## Using the Interactive API Docs

The easiest way to use the API is through the interactive documentation:

1. Start the server
2. Open http://localhost:8000/docs in your browser
3. Click on any endpoint (e.g., `POST /incidents`)
4. Click "Try it out"
5. Fill in the request body
6. Click "Execute"
7. See the response

## Python Example Script

Here's a complete Python script to use the API:

```python
import requests
import time

API_BASE = "http://localhost:8000"

# Step 1: Create incident
response = requests.post(f"{API_BASE}/incidents", json={
    "time_window_start": "2024-01-15T10:00:00Z",
    "time_window_end": "2024-01-15T11:00:00Z",
    "logs": [
        {
            "timestamp": "2024-01-15T10:05:00Z",
            "level": "ERROR",
            "message": "Database connection failed"
        }
    ],
    "metrics": [
        {
            "timestamp": "2024-01-15T10:05:00Z",
            "metric_name": "database_connections",
            "value": 5.0
        }
    ]
})
incident = response.json()
incident_id = incident["incident_id"]
print(f"Created incident {incident_id}")

# Step 2: Wait for analysis to complete
while True:
    response = requests.get(f"{API_BASE}/incidents/{incident_id}")
    status = response.json()["status"]
    if status == "completed":
        break
    elif status == "failed":
        print("Analysis failed!")
        exit(1)
    print(f"Status: {status}, waiting...")
    time.sleep(2)

# Step 3: Get results
hypotheses = requests.get(f"{API_BASE}/incidents/{incident_id}/hypotheses").json()
print("\nTop Hypothesis:", hypotheses["hypotheses"][0]["description"])

report = requests.get(f"{API_BASE}/incidents/{incident_id}/report").text
print("\nReport preview:")
print(report[:500])
```

## Data Formats

### Log Format

Each log entry should have:
- `timestamp` (ISO 8601 format): When the log occurred
- `level` (string): Log level (ERROR, WARNING, INFO, etc.)
- `message` (string): Log message content

Example:
```json
{
  "timestamp": "2024-01-15T10:05:00Z",
  "level": "ERROR",
  "message": "Database connection failed: timeout after 30s"
}
```

### Metrics Format

Each metric entry should have:
- `timestamp` (ISO 8601 format): When the metric was recorded
- `metric_name` (string): Name of the metric
- `value` (number): Metric value

Example:
```json
{
  "timestamp": "2024-01-15T10:05:00Z",
  "metric_name": "database_connections",
  "value": 50.0
}
```

## Understanding Results

### Confidence Scores

Hypotheses are ranked by confidence score (0.0 to 1.0):
- **0.8-1.0**: High confidence - very likely root cause
- **0.5-0.8**: Medium confidence - possible root cause
- **0.0-0.5**: Low confidence - less likely

### Hypothesis Types

The system classifies hypotheses into categories:
- **database**: Database connectivity or performance issues
- **network**: Network connectivity or latency issues
- **memory**: Memory exhaustion or leaks
- **cpu**: CPU resource constraints
- **disk**: Disk I/O or storage issues
- **service**: Service availability or performance degradation

### Evidence Links

Each hypothesis includes evidence links to:
- **Log clusters**: Groups of similar error logs
- **Metric anomalies**: Detected anomalies in metrics
- **Timeline events**: Chronological events

## Troubleshooting

### Analysis Takes Too Long

- Check server logs for errors
- Verify logs/metrics format is correct
- Try with smaller datasets first

### No Hypotheses Generated

- Ensure you have ERROR or WARNING level logs
- Check that metrics have anomalous values
- Verify time windows overlap

### Analysis Failed

- Check incident status: `GET /incidents/{id}`
- Look at `error_message` field
- Check server logs for details

## Example Use Cases

### 1. Database Connection Issues

```json
{
  "logs": [
    {"timestamp": "2024-01-15T10:05:00Z", "level": "ERROR", "message": "Database connection failed"},
    {"timestamp": "2024-01-15T10:06:00Z", "level": "ERROR", "message": "Database connection failed"}
  ],
  "metrics": [
    {"timestamp": "2024-01-15T10:05:00Z", "metric_name": "database_connections", "value": 50.0},
    {"timestamp": "2024-01-15T10:06:00Z", "metric_name": "database_connections", "value": 2.0}
  ]
}
```

### 2. Memory Issues

```json
{
  "logs": [
    {"timestamp": "2024-01-15T10:05:00Z", "level": "ERROR", "message": "Out of memory error"},
    {"timestamp": "2024-01-15T10:06:00Z", "level": "WARNING", "message": "Memory usage high: 95%"}
  ],
  "metrics": [
    {"timestamp": "2024-01-15T10:05:00Z", "metric_name": "memory_usage", "value": 95.0},
    {"timestamp": "2024-01-15T10:06:00Z", "metric_name": "memory_usage", "value": 98.0}
  ]
}
```

### 3. Service Degradation

```json
{
  "logs": [
    {"timestamp": "2024-01-15T10:05:00Z", "level": "ERROR", "message": "API endpoint /users returned 500"},
    {"timestamp": "2024-01-15T10:06:00Z", "level": "ERROR", "message": "API endpoint /users returned 500"}
  ],
  "metrics": [
    {"timestamp": "2024-01-15T10:05:00Z", "metric_name": "request_latency", "value": 5000.0},
    {"timestamp": "2024-01-15T10:06:00Z", "metric_name": "request_latency", "value": 8000.0}
  ]
}
```

## Next Steps

- Explore the API documentation at http://localhost:8000/docs
- Try different log and metric combinations
- Review generated reports to understand the analysis
- Check stored artifacts in `app/storage/artifacts/`

