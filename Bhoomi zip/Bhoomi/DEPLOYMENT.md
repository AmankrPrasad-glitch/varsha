# BHOOMI Deployment & Operations Guide
## Running, Packaging & Deploying the Teesta Terrain Intelligence Platform

---

## 1. Quick Start (Local Development)

### 1.1 Prerequisites
- **Operating System**: Windows 10/11, macOS, or Ubuntu 20.04/22.04 LTS
- **Python**: Version `3.12.x`
- **Node.js** (Optional, for `npm run dev`): Version `18+`

### 1.2 Running via NPM
From the repository root directory:
```bash
# Start server with live hot-reloading on http://127.0.0.1:8000
npm run dev

# Run full 32-test automated verification suite
npm test
```

### 1.3 Running via Python Directly
```powershell
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir src
```

```bash
# Linux / macOS Bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir src
```

---

## 2. Docker Containerization

### 2.1 Multi-Stage Production `Dockerfile`
To containerize BHOOMI for Kubernetes or Docker host environments:

```dockerfile
# Stage 1: Build & GDAL dependencies
FROM python:3.12-slim as base

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgdal-dev \
    gdal-bin \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source & raster deliverables
COPY config.py .
COPY src/ src/
COPY data/output/ data/output/
COPY outputs/ outputs/

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["python", "-m", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### 2.2 `docker-compose.yml`
```yaml
version: '3.8'

services:
  bhoomi-terrain:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: bhoomi_core
    ports:
      - "8000:8000"
    volumes:
      - ./data/output:/app/data/output:ro
      - ./outputs:/app/outputs:ro
    restart: unless-stopped
    environment:
      - HOST=0.0.0.0
      - PORT=8000
```

---

## 3. Production Reverse Proxy Configuration (Nginx)

When deploying behind an Nginx reverse proxy with SSL termination:

```nginx
server {
    listen 80;
    server_name bhoomi.terrain.gov.in;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bhoomi.terrain.gov.in;

    ssl_certificate /etc/letsencrypt/live/bhoomi.terrain.gov.in/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/bhoomi.terrain.gov.in/privkey.pem;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Disable proxy buffering for streaming simulation grids
        proxy_buffering off;
        proxy_read_timeout 120s;
    }
}
```

---

## 4. Air-Gapped Field Deployment (Disaster Zone Laptop)

In active disaster zones where satellite and cellular networks are compromised:

1. **Self-Contained Rasters**: All elevation and slope analysis queries rely solely on `data/output/teesta_elevation.tif` and `data/output/slope.tif`. No external APIs are polled.
2. **Offline Basemap Mode**: If internet access is unavailable, the Leaflet maps continue functioning seamlessly using the offline pre-rendered canvas raster overlay. (Optional: bundle local vector MBTiles via an offline tile server like TileServer GL).
3. **Hardware Requirements**:
   - Minimum: Dual-Core CPU, 4 GB RAM, 1 GB free SSD storage.
   - Recommended: Quad-Core i5/i7, 8 GB RAM.
