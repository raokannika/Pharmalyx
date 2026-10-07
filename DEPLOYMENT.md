# PHARMALYX — PRODUCTION DEPLOYMENT & OPERATIONS GUIDE

This document provides complete instructions for deploying, configuring, and maintaining the **Pharmalyx** Pharmaceutical Research Intelligence platform across local, containerized (Docker), and cloud environments.

---

## 📋 Table of Contents

1. [A. Prerequisites](#a-prerequisites)
2. [B. Environment Variables](#b-environment-variables)
3. [C. Backend Local Development](#c-backend-local-development)
4. [D. Backend Production & Docker Deployment](#d-backend-production--docker-deployment)
5. [E. SQLite Database Persistence](#e-sqlite-database-persistence)
6. [F. CORS Configuration](#f-cors-configuration)
7. [G. Flutter Web Production Build](#g-flutter-web-production-build)
8. [H. Android Release Preparation](#h-android-release-preparation)
9. [I. Health Checks & Monitoring](#i-health-checks--monitoring)
10. [J. Troubleshooting Guide](#j-troubleshooting-guide)
11. [K. Common Configuration Mistakes](#k-common-configuration-mistakes)

---

## A. Prerequisites

### Required Runtimes:
- **Backend**: Python 3.10, 3.11, or 3.12
- **Frontend**: Flutter SDK 3.19+ (Dart 3.3+)
- **Containerization (Optional)**: Docker 24.0+ & Docker Compose v2.20+
- **Android Builds (Optional)**: Java JDK 17 or 21 (Gradle 8.12+ compatibility) and Android SDK 34+

---

## B. Environment Variables

### Backend Configuration (`backend/.env` or Container Environment)

| Variable | Type | Default | Description | Required |
| :--- | :---: | :---: | :--- | :---: |
| `GEMINI_API_KEY` | String | `""` | Google AI Studio API key for Gemini 2.5 synthesis | Required for Live LLM |
| `GROQ_API_KEY` | String | `""` | Groq Cloud API key for Llama-3.3-70b synthesis | Optional |
| `USE_GEMINI` | Boolean | `true` | Enable Google Gemini provider | Optional |
| `USE_GROQ` | Boolean | `false` | Enable Groq LLM provider | Optional |
| `PUBMED_API_KEY` | String | `""` | NCBI Entrez API key (allows 10 req/sec vs 3 req/sec) | Recommended |
| `DRUGBANK_API_KEY` | String | `""` | DrugBank Commercial API key for monographs | Optional |
| `BACKEND_HOST` | String | `"0.0.0.0"` | Host address for FastAPI server | Required |
| `BACKEND_PORT` | Integer | `8000` | Port for FastAPI server | Required |
| `DEBUG` | Boolean | `false` | Enable debug logs & reload. Defaults to `false` in production. | Required |
| `CORS_ALLOWED_ORIGINS` | String | `localhost ports` | Comma-separated allowed HTTP/HTTPS origins | Required in Prod |
| `SQLITE_DB_PATH` | String | `"data/pharmalyx.db"`| Absolute or relative path to SQLite database file | Required |

### Frontend Configuration (Build-time Dart Define or Runtime `.env`)

| Variable | Method | Example | Description |
| :--- | :---: | :---: | :--- |
| `API_BASE_URL` | `--dart-define` or `.env` | `https://api.pharmalyx.example.com` | Base URL of the backend API gateway |
| `BACKEND_URL` | `--dart-define` or `.env` | `https://api.pharmalyx.example.com` | Fallback alias for backend API base URL |
| `USE_MOCK_FALLBACK` | `.env` | `true` | Toggle mock response fallback when offline |

---

## C. Backend Local Development

### 1. Setup Virtual Environment
```bash
cd backend
python -m venv venv

# Windows
.\venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Local Environment
```bash
cp .env.example .env
# Edit .env and insert your GEMINI_API_KEY and PUBMED_API_KEY
```

### 3. Run FastAPI Development Server
```bash
# Start with DEBUG mode and hot-reload enabled
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
- Interactive Swagger UI: `http://localhost:8000/docs`
- Health Endpoint: `http://localhost:8000/api/v1/health`

---

## D. Backend Production & Docker Deployment

### 1. Standalone Production Execution
Run without `--reload` and ensure `DEBUG=false`:
```bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```

### 2. Docker Container Deployment

The backend includes a dedicated multi-stage production Dockerfile (`backend/Dockerfile`).

#### Build Docker Image:
```bash
cd backend
docker build -t pharmalyx-backend:latest .
```

#### Run Docker Container with Persistent Volume:
```bash
docker run -d \
  --name pharmalyx-api \
  -p 8000:8000 \
  -e GEMINI_API_KEY="your_api_key_here" \
  -e PUBMED_API_KEY="your_pubmed_key_here" \
  -e CORS_ALLOWED_ORIGINS="https://app.pharmalyx.com,https://pharmalyx.ai" \
  -e DEBUG="false" \
  -v pharmalyx_data:/app/data \
  --restart unless-stopped \
  pharmalyx-backend:latest
```

### 3. Docker Compose Deployment
```bash
# Start services in background
docker compose up -d

# View logs
docker compose logs -f

# Stop services
docker compose down
```

---

## E. SQLite Database Persistence

Pharmalyx uses an asynchronous SQLite database engine (`aiosqlite`) to persist:
- Research session history and metadata (`sessions` table)
- Individual queries and parameters (`queries` table)
- Investigation result payloads and citations (`investigation_results` table)
- Downloadable report logs (`reports` table)
- Query response cache (`query_cache` table)

### Storage Location & Backup:
- **Default path inside container**: `/app/data/pharmalyx.db`
- **Host mount**: `./backend/data:/app/data`
- **Backup**: SQLite supports live online backups. To backup on the host:
  ```bash
  sqlite3 backend/data/pharmalyx.db ".backup 'backend/data/pharmalyx_backup_$(date +%Y%m%d).db'"
  ```

---

## F. CORS Configuration

To secure cross-origin requests from Flutter Web clients:
1. In `backend/.env` or container environment, set `CORS_ALLOWED_ORIGINS` to your production domain(s):
   ```env
   CORS_ALLOWED_ORIGINS=https://app.pharmalyx.com,https://staging.pharmalyx.com
   ```
2. **Wildcard & Credentials Policy**:
   - If specific origins are provided, `allow_credentials=True` is safely permitted.
   - If `CORS_ALLOWED_ORIGINS=*` is specified, the system automatically disables `allow_credentials` to maintain browser specification compliance.
   - If `CORS_ALLOWED_ORIGINS` is unset in production (`DEBUG=false`), CORS defaults to a closed state.

---

## G. Flutter Web Production Build

The Flutter frontend supports compile-time URL injection via `--dart-define`.

### 1. Local Web Development:
```bash
flutter run -d chrome
```

### 2. Production Web Build:
```bash
flutter build web --release --dart-define=API_BASE_URL=https://api.pharmalyx.example.com
```

### 3. Output Artifact:
- Compiled static assets are output to `build/web/`.
- Deploy the contents of `build/web/` to any static web host (Nginx, AWS S3 / CloudFront, Firebase Hosting, Cloudflare Pages).

---

## H. Android Release Preparation

### 1. Application Metadata
- **Package Name / Namespace**: `com.example.pharmalyx_app` (defined in `android/app/build.gradle.kts`)
- **Minimum SDK**: Android 21 (Lollipop)
- **Target SDK**: Android 34 (Android 14)

### 2. Signing Configuration Prerequisite
Before publishing to Google Play or distributing production APKs:
1. Generate an upload keystore:
   ```bash
   keytool -genkey -v -keystore upload-keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias upload
   ```
2. Create `android/key.properties` (never commit to git):
   ```properties
   storePassword=your_store_password
   keyPassword=your_key_password
   keyAlias=upload
   storeFile=../upload-keystore.jks
   ```
3. Update `android/app/build.gradle.kts` release signing config to load `key.properties`.

### 3. Release Build Command:
```bash
# Build Universal APK
flutter build apk --release --dart-define=API_BASE_URL=https://api.pharmalyx.example.com

# Build Google Play App Bundle (.aab)
flutter build appbundle --release --dart-define=API_BASE_URL=https://api.pharmalyx.example.com
```

---

## I. Health Checks & Monitoring

### 1. Liveness & Readiness Endpoint
```http
GET /api/v1/health
```
Response:
```json
{
  "status": "healthy",
  "service": "Pharmalyx Backend API",
  "version": "1.0.0",
  "providers": {
    "use_gemini": true,
    "use_groq": false,
    "has_gemini_key": true,
    "has_groq_key": false,
    "has_pubmed_key": true,
    "has_drugbank_key": false
  }
}
```

---

## J. Troubleshooting Guide

### 1. CORS Blocked on Web Browser:
- **Symptom**: `XMLHttpRequest error` in browser console.
- **Solution**: Ensure your web client's exact protocol and origin (e.g. `https://app.pharmalyx.com`) is present in `CORS_ALLOWED_ORIGINS` on the backend.

### 2. HTTP 429 / Quota Limit Encountered:
- **Behavior**: Pharmalyx will automatically bypass retries and execute the deterministic 17-section fallback report to guarantee pipeline completion.
- **Solution**: Check API key quotas on Google AI Studio or configure a `GROQ_API_KEY` for automatic provider failover.

### 3. SQLite Database Locked Error:
- **Cause**: Concurrent write attempts from multiple independent processes.
- **Solution**: The backend uses WAL mode and connection pooling via `aiosqlite`. Ensure only one FastAPI container process accesses the SQLite file.

---

## K. Common Configuration Mistakes

1. **Hardcoding localhost in release builds**:
   - Always specify `--dart-define=API_BASE_URL=https://your-api.com` when running `flutter build web --release`.
2. **Setting `DEBUG=true` in production**:
   - Running with `DEBUG=true` exposes verbose stack traces and increases log overhead. Always default to `DEBUG=false` in production.
3. **Committing `.env` with live keys**:
   - Keep `.env` in `.gitignore` and distribute credentials only through secure secret managers or CI/CD pipelines.

---

*Pharmalyx Platform — Production Deployment Guide.*
