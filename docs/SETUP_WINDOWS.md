# Windows Setup Guide

Complete setup instructions for developing and deploying OpenWebAnswer on Windows 10/11.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Python Environment Setup](#python-environment-setup)
3. [Database Setup](#database-setup)
4. [Backend Configuration](#backend-configuration)
5. [Frontend Setup](#frontend-setup)
6. [Running the Application](#running-the-application)
7. [Docker Setup (Optional)](#docker-setup-optional)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

- **OS**: Windows 10 version 1909+ or Windows 11
- **RAM**: Minimum 8GB (16GB recommended)
- **Disk Space**: 10GB free space
- **Network**: Internet connection for downloading packages and LLM models

### Required Software

Install these before proceeding:

1. **Python 3.10 or 3.11**
   - Download from: https://www.python.org/downloads/
   - **IMPORTANT**: Check "Add Python to PATH" during installation
   - Verify: Open PowerShell and run `python --version`

2. **Node.js 16+**
   - Download from: https://nodejs.org/
   - Choose LTS (Long-Term Support) version
   - Verify: Run `node --version` and `npm --version`

3. **Git for Windows**
   - Download from: https://git-scm.com/download/win
   - Verify: Run `git --version`

4. **Visual Studio Build Tools (Optional but Recommended)**
   - Needed for compiling some Python packages
   - Download from: https://visualstudio.microsoft.com/downloads/
   - Select "Desktop development with C++"

---

## Python Environment Setup

### Step 1: Clone the Repository

```powershell
# Navigate to your desired location
cd C:\Users\YourUsername\Projects

# Clone the repository
git clone https://github.com/yourusername/OpenWebAnswer.git
cd OpenWebAnswer
```

### Step 2: Create Virtual Environment

```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On PowerShell:
.\venv\Scripts\Activate.ps1

# If you get an execution policy error, run this first:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# After activating, your prompt should show: (venv) PS C:\...
```

### Step 3: Install Python Dependencies

```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install backend dependencies
pip install -r requirements.txt

# Verify installation
pip list | grep -E "fastapi|sqlalchemy|faiss|torch"
```

### Step 4: Verify FAISS Installation

FAISS (Facebook AI Similarity Search) requires special handling on Windows:

```powershell
# Test FAISS import
python -c "import faiss; print(f'FAISS version: {faiss.__version__}')"

# If this fails, install FAISS from conda-forge (recommended):
pip install faiss-cpu
# OR for GPU support (CUDA 11.8+):
# pip install faiss-gpu
```

---

## Database Setup

### Step 1: Initialize SQLite Database

```powershell
# The database will be created automatically on first run
# But you can manually initialize it:

python -c "from backend.database.init_db import init_database; init_database()"
```

This creates:
- SQLite database file: `storage/database.db`
- Required tables: documents, chunks, queries, analytics, followups
- Performance indexes on key columns

### Step 2: Verify Database Creation

```powershell
# Check if database was created
Test-Path "storage/database.db"

# You can inspect the database with sqlite3 (if installed):
# sqlite3 storage/database.db
# .tables  (shows all tables)
# .schema  (shows schema)
```

---

## Backend Configuration

### Step 1: Create Environment File

Create `.env` file in the project root:

```powershell
# Windows PowerShell
New-Item -Path "." -Name ".env" -ItemType "file"

# Or manually create: Copy example.env to .env
Copy-Item example.env .env
```

### Step 2: Configure Environment Variables

Edit `.env` with your settings:

```env
# Backend Server
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8000
DEBUG=true
LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./storage/database.db

# Embedding Model (huggingface)
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384

# Vector Store
FAISS_INDEX_PATH=storage/vector_store/
FAISS_METADATA_PATH=storage/metadata/

# LLM Configuration
LLM_PROVIDER=huggingface  # Options: openai, anthropic, ollama, huggingface
# For OpenAI:
# OPENAI_API_KEY=sk-...
# For Anthropic:
# ANTHROPIC_API_KEY=sk-ant-...

# Search Engine
SEARCH_ENGINE=google  # Options: google, bing, duckduckgo

# Frontend URL
FRONTEND_URL=http://localhost:5173

# Feature Flags
ENABLE_BACKGROUND_JOBS=true
ENABLE_CACHING=true
ENABLE_ANALYTICS=true

# Cache TTL (in days)
QUERY_CACHE_TTL_DAYS=7
DOCUMENT_CACHE_TTL_DAYS=30

# Analytics Retention
ANALYTICS_RETENTION_DAYS=90
```

### Step 3: Verify Configuration

```powershell
# Test that environment loads correctly
python -c "from backend.core.config import settings; print(f'Backend: {settings.backend_host}:{settings.backend_port}')"
```

---

## Frontend Setup

### Step 1: Install Node Dependencies

```powershell
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Verify installation
npm list react
```

### Step 2: Configure Frontend

Create `frontend/.env.local`:

```env
VITE_API_URL=http://127.0.0.1:8000
VITE_APP_NAME=OpenWebAnswer
```

---

## Running the Application

### Option 1: Run Backend and Frontend Separately

#### Terminal 1: Backend

```powershell
# Activate virtual environment (if not already active)
.\venv\Scripts\Activate.ps1

# Run backend server
python -m backend.main

# Expected output:
# INFO:     Uvicorn running on http://127.0.0.1:8000
# INFO:     Application startup complete
```

#### Terminal 2: Frontend

```powershell
# Navigate to frontend
cd frontend

# Start development server
npm run dev

# Expected output:
# Local:     http://localhost:5173/
# Press q to quit
```

Access the application at: **http://localhost:5173**

### Option 2: Run with Docker Compose

See [Docker Setup](#docker-setup-optional) section.

---

## Testing the Setup

### Verify Backend

```powershell
# Check API health
curl http://127.0.0.1:8000/api/health

# Try a query
$body = @{
    question = "What is Python?"
    mode = "hybrid"
    top_k = 5
} | ConvertTo-Json

curl -Method POST `
    -Uri "http://127.0.0.1:8000/api/query" `
    -ContentType "application/json" `
    -Body $body

# Check analytics
curl http://127.0.0.1:8000/api/analytics/health
```

### Verify Frontend

Open browser and navigate to: http://localhost:5173
- Page should load without errors
- Try submitting a question
- Check browser console for errors (F12)

---

## Docker Setup (Optional)

### Prerequisites

- Docker Desktop for Windows
- Download from: https://www.docker.com/products/docker-desktop

### Running with Docker Compose

```powershell
# Verify Docker is installed
docker --version
docker-compose --version

# Build and run containers
docker-compose up -d

# Check container status
docker-compose ps

# View logs
docker-compose logs -f backend

# Access application
# Backend: http://localhost:8000
# Frontend: http://localhost:3000

# Stop containers
docker-compose down
```

### Docker Commands

```powershell
# Build images
docker-compose build

# Run in background
docker-compose up -d

# Run in foreground (see logs)
docker-compose up

# Stop all containers
docker-compose down

# Remove volumes (delete database)
docker-compose down -v

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend
```

---

## Troubleshooting

### Python Not Found

**Problem**: `python: The term 'python' is not recognized`

**Solution**:
```powershell
# Check Python installation
python --version

# If not found, add Python to PATH:
# 1. Win+R → sysdm.cpl → Environment Variables
# 2. Add Python installation folder to PATH
# 3. Restart PowerShell

# Or use full path:
C:\Users\YourUsername\AppData\Local\Programs\Python\Python311\python.exe --version
```

### Virtual Environment Issues

**Problem**: `venv\Scripts\Activate.ps1 is not digitally signed`

**Solution**:
```powershell
# Set execution policy (PowerShell as Administrator)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Or use Command Prompt instead:
venv\Scripts\activate.bat
```

### FAISS Installation Failed

**Problem**: FAISS pip install fails

**Solution**:
```powershell
# Method 1: Use conda (recommended for Windows)
conda install -c conda-forge faiss-cpu

# Method 2: Pre-built wheel
pip install faiss-cpu

# Method 3: Check for Visual C++ Build Tools
# Install Visual Studio Build Tools if not present
```

### Port Already in Use

**Problem**: `Address already in use: ('127.0.0.1', 8000)`

**Solution**:
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill process (replace PID with actual number)
taskkill /PID <PID> /F

# Or use different port:
python -m uvicorn backend.main:app --port 8001
```

### Database Lock Error

**Problem**: `database is locked` error

**Solution**:
```powershell
# Delete the database and let it recreate
Remove-Item storage/database.db

# Or check for processes holding the lock:
Get-Process | Where-Object {$_.Handles -gt 100}
```

### Frontend Build Errors

**Problem**: `npm install` fails

**Solution**:
```powershell
# Clear npm cache
npm cache clean --force

# Reinstall dependencies
rm -r node_modules package-lock.json
npm install

# Update npm
npm install -g npm@latest
```

### Embedding Model Download Issues

**Problem**: Model download timeout or insufficient disk space

**Solution**:
```powershell
# Pre-download model manually
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

# Or use smaller model:
# EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2  (384 dim, 22MB)
# EMBEDDING_MODEL=all-MiniLM-L6-v2                        (384 dim)
```

### LLM API Errors

**Problem**: OpenAI/Anthropic API key not working

**Solution**:
```powershell
# Verify API key in .env
Get-Content .env | findstr "API_KEY"

# Test connection
python -c "import openai; openai.api_key='your-key-here'; openai.Model.list()"

# Or use local Ollama instead
# Install from: https://ollama.ai
# Set: LLM_PROVIDER=ollama
```

---

## Performance Optimization

### Enable GPU Support (NVIDIA)

```powershell
# Install CUDA Toolkit 11.8
# Download from: https://developer.nvidia.com/cuda-11-8-0-download-archive

# Install GPU-enabled packages
pip uninstall faiss-cpu torch -y
pip install faiss-gpu torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Increase Cache Performance

Edit `.env`:

```env
# Larger cache reduces database queries
DOCUMENT_CACHE_TTL_DAYS=60      # Keep cached docs longer
QUERY_CACHE_TTL_DAYS=14         # Keep query results longer

# Vector store optimization
FAISS_REBUILD_INTERVAL_HOURS=24 # Rebuild index daily
```

### Database Optimization

```powershell
# Run maintenance (backend will do this automatically)
python -c "from backend.jobs.cleanup_scheduler import CleanupScheduler; cs = CleanupScheduler(); cs.vacuum_database()"
```

---

## Next Steps

1. **Run the Application**: Follow [Running the Application](#running-the-application)
2. **Test Functionality**: Check [Testing the Setup](#testing-the-setup)
3. **Review Architecture**: See [ARCHITECTURE.md](ARCHITECTURE.md)
4. **Check API Endpoints**: See [API.md](API.md)
5. **Development Guide**: See [DEVELOPMENT.md](DEVELOPMENT.md)

---

## Support & Resources

- **GitHub Issues**: Report bugs and request features
- **Documentation**: Check `/docs/` and [README.md](README.md)
- **API Documentation**: http://localhost:8000/docs (when running)
- **Logs**: Check `logs/` directory for detailed information

---

**Last Updated**: December 13, 2025 (Phase 7: Final Verification)
**Version**: 1.0.0
