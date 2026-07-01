# Conversational SHL Assessment Recommender

FastAPI service for recommending SHL Individual Test Solutions from a stateless conversation history. The recommender is deterministic: no LLM decides recommendations, assessment names, or URLs. Every returned recommendation comes from the local catalog.

## Overview

Recruiters can ask for assessments in natural language, refine requirements over multiple turns, and compare catalog assessments. The API remains stateless: each `POST /chat` request includes the full conversation history, and the server stores no per-user state.

Supported behavior:

- Clarifies vague requests with one concise question.
- Recommends 1 to 10 catalog assessments after enough context exists.
- Refines recommendations using the full message history.
- Compares assessments using only catalog fields.
- Refuses hiring, interview, legal, salary, prompt-injection, and unrelated requests.

## Architecture

The project follows a clean architecture layout:

- `app/api`: FastAPI routes.
- `app/schemas`: request and response contracts.
- `app/catalog`: scraping, parsing, normalization, and index build helpers.
- `app/retrieval`: BM25, optional semantic search, reranking, comparison.
- `app/agent`: deterministic intent detection, constraint extraction, policy, response building.
- `app/services`: application service orchestration.
- `data`: local catalog and generated indexes.
- `scripts`: catalog scraping and index building.
- `evaluation`: offline replay metrics.

Ranking uses a weighted score:

- Role fit: 45%
- Skill fit: 30%
- Test type fit: 15%
- Seniority: 5%
- Keyword overlap: 5%

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

For a lighter local install, semantic dependencies can be skipped if `ENABLE_SEMANTIC_SEARCH=false`; BM25 and deterministic reranking are enough for normal operation.

## Run

```bash
uvicorn app.main:app --reload
```

Health check:

```bash
curl http://localhost:8000/health
```

Chat:

```bash
curl -X POST http://localhost:8000/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"messages\":[{\"role\":\"user\",\"content\":\"Hiring a mid level Java developer.\"}]}"
```

## Build Catalog

The repository includes a small offline seed in `data/catalog.json` so tests and demos work without network access.

To refresh from SHL product catalog pages:

```bash
python scripts/scrape_catalog.py
python scripts/build_index.py
```

The scraper crawls SHL product catalog URLs and excludes job-solution links.

## Run Tests

```bash
pytest
```

## Offline Evaluation

```bash
python evaluation/replay.py
```

The replay prints a Recall@10 proxy, average turns, schema violations, hallucinated URLs, and average latency.

## Deployment

Build and run locally with Docker:

```bash
docker build -t shl-recommender .
docker run -p 8000:8000 --env-file .env.example shl-recommender
```

Render deployment:

1. Create a new Web Service from this repository.
2. Use Python 3.12.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables from `.env.example`.

## API Contract

`GET /health`

```json
{"status":"ok"}
```

`POST /chat`

Request:

```json
{
  "messages": [
    {"role": "user", "content": "Hiring a Java developer."}
  ]
}
```

Response:

```json
{
  "reply": "Here are SHL assessments that match the current requirements.",
  "recommendations": [
    {
      "name": "Java 8 (New)",
      "url": "https://www.shl.com/solutions/products/product-catalog/view/java-8-new/",
      "test_type": "Knowledge"
    }
  ],
  "end_of_conversation": false
}
```

This response schema is used for every path, including clarification and refusal.

