# Customer Data Pipeline

## Overview

This project implements a containerized data pipeline that ingests customer data from a mock Flask API into PostgreSQL using a FastAPI service.

## Architecture

Flask (Mock API) → FastAPI (Ingestion Service) → PostgreSQL

## Services

* **mock-server**: Flask API serving paginated customer data
* **pipeline-service**: FastAPI service for ingestion and querying
* **postgres**: Database for persistent storage

## Setup Instructions

### 1. Start all services

```bash
docker-compose up --build
```

### 2. Test Flask API

```bash
curl "http://localhost:5000/api/customers?page=1&limit=5"
```

### 3. Ingest data into PostgreSQL

```bash
curl -X POST http://localhost:8000/api/ingest
```

### 4. Fetch data from DB

```bash
curl "http://localhost:8000/api/customers?page=1&limit=5"
```

## Key Features

* Pagination-aware ingestion
* Idempotent upsert using PostgreSQL `ON CONFLICT`
* Dockerized multi-service architecture
* Health-aware service orchestration

## Tech Stack

* Python (FastAPI, Flask)
* PostgreSQL
* SQLAlchemy
* Docker & Docker Compose
