# Linux Setup Guide

Complete setup instructions for developing and deploying OpenWebAnswer on Linux (Ubuntu/Debian).

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Python Environment Setup](#python-environment-setup)
3. [Database Setup](#database-setup)
4. [Backend Configuration](#backend-configuration)
5. [Frontend Setup](#frontend-setup)
6. [Running the Application](#running-the-application)
7. [Systemd Service Setup (Optional)](#systemd-service-setup-optional)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

- **OS**: Ubuntu 20.04 LTS or later / Debian 11 or later
- **RAM**: Minimum 8GB (16GB recommended)
- **Disk Space**: 10GB free space
- **Network**: Internet connection for downloading packages and LLM models

### Install Required Software

Open terminal and run:

```bash
# Update package manager
sudo apt-get update
sudo apt-get upgrade -y

# Install Python 3.10+
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev

# Install Node.js 16+ (via NodeSource)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install Git
sudo apt-get install -y git

# Install build essentials (for compiling Python packages)
sudo apt-get install -y build-essential libssl-dev libffi-dev

# Install SQLite3 tools
sudo apt-get install -y sqlite3

# Verify installations
python3.11 --version
node --version
npm --version
git --version
```

---

## Python Environment Setup

### Step 1: Clone the Repository

```bash
# Navigate to your desired location
cd ~/projects
mkdir -p OpenWebAnswer
cd OpenWebAnswer

# Clone the repository
git clone https://github.com/yourusername/OpenWebAnswer.git .

# Or if cloning into new directory:
git clone https://github.com/yourusername/OpenWebAnswer.git
cd OpenWebAnswer
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment using Python 3.11
python3.11 -m venv venv

# Activate virtual environment
source venv/bin/activate

# After activating, your prompt should show: (venv) user@host:~$
```

### Step 3: Install Python Dependencies

```bash
# Upgrade pip, setuptools, and wheel
python -m pip install --upgrade pip setuptools wheel

# Install backend dependencies
pip install -r requirements.txt

# Verify key packages installed
pip list | grep -E "fastapi|sqlalchemy|faiss|torch"
```

### Step 4: Verify FAISS Installation

FAISS (Facebook AI Similarity Search) requires proper installation on Linux:

```bash
# Test FAISS import
python -c "import faiss; print(f'FAISS version: {faiss.__version__}')"

# If this works, you're good to go!
# If not, try reinstalling:
pip install --upgrade --force-reinstall faiss-cpu
```

---

## Database Setup

### Step 1: Initialize SQLite Database

```bash
# The database will be created automatically on first run
# But you can manually initialize it:

python -c "from backend.database.init_db import init_database; init_database()"
```

This creates:
- SQLite database file: `storage/database.db`
- Required tables: documents, chunks, queries, analytics, followups
- Performance indexes on key columns

### Step 2: Verify Database Creation

```bash
# Check if database was created
test -f storage/database.db && echo "Database exists" || echo "Database not found"

# Inspect the database with sqlite3
sqlite3 storage/database.db
# Once in SQLite prompt:
# .tables    (shows all tables)
# .schema    (shows schema)
# .quit      (exit)
```

---

## Backend Configuration

### Step 1: Create Environment File

```bash
# Copy example configuration
cp .env.example .env

# Or create new .env file
touch .env
```

### Step 2: Configure Environment Variables

Edit `.env` with your settings:

```bash
# Open .env in your preferred editor
nano .env
# or
vim .env
```

Add/modify these settings:

```env
# Backend Server
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
DEBUG=false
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
# For Ollama (local):
# OLLAMA_BASE_URL=http://localhost:11434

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

```bash
# Test that environment loads correctly
python -c "from backend.core.config import settings; print(f'Backend: {settings.backend_host}:{settings.backend_port}')"
```

---

## Frontend Setup

### Step 1: Install Node Dependencies

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Verify installation
npm list react
```

### Step 2: Configure Frontend

```bash
# Create .env.local file
cat > .env.local << EOF
VITE_API_URL=http://localhost:8000
VITE_APP_NAME=OpenWebAnswer
EOF
```

---

## Running the Application

### Option 1: Run Backend and Frontend Separately

#### Terminal 1: Backend

```bash
# Navigate to project root
cd ~/projects/OpenWebAnswer

# Activate virtual environment
source venv/bin/activate

# Run backend server
python -m backend.main

# Expected output:
# INFO:     Uvicorn running on http://0.0.0.0:8000
# INFO:     Application startup complete
```

#### Terminal 2: Frontend

```bash
# Navigate to frontend
cd ~/projects/OpenWebAnswer/frontend

# Start development server
npm run dev

# Expected output:
# > vite
# VITE v4.x.x  ready in XXX ms
# ➜  Local:   http://localhost:5173/
```

Access the application at: **http://localhost:5173**

### Option 2: Run with Docker

See [Docker Installation](SETUP_WINDOWS.md#docker-setup-optional) for Docker instructions (works on Linux too).

### Option 3: Using GNU Screen or tmux (Persistent Sessions)

```bash
# Using tmux (recommended)
tmux new-session -d -s openwebansw -c ~/projects/OpenWebAnswer

# Create backend window
tmux new-window -t openwebansw -n backend -c ~/projects/OpenWebAnswer
tmux send-keys -t openwebansw:backend 'source venv/bin/activate && python -m backend.main' Enter

# Create frontend window
tmux new-window -t openwebansw -n frontend -c ~/projects/OpenWebAnswer/frontend
tmux send-keys -t openwebansw:frontend 'npm run dev' Enter

# View session
tmux list-sessions

# Attach to session
tmux attach-session -t openwebansw

# View windows: Ctrl+B then W
# Switch windows: Ctrl+B then arrow keys
```

---

## Testing the Setup

### Verify Backend

```bash
# Check API health
curl http://localhost:8000/api/health

# Try a query
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Python?", "mode": "hybrid", "top_k": 5}'

# Check analytics
curl http://localhost:8000/api/analytics/health
```

### Verify Frontend

Open browser and navigate to: http://localhost:5173
- Page should load without errors
- Try submitting a question
- Check browser console for errors (F12)

---

## Systemd Service Setup (Optional)

Run OpenWebAnswer as a system service:

### Step 1: Create Backend Service

```bash
# Create service file
sudo tee /etc/systemd/system/openwebanswr-backend.service > /dev/null << EOF
[Unit]
Description=OpenWebAnswer Backend Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME/projects/OpenWebAnswer
Environment="PATH=$HOME/projects/OpenWebAnswer/venv/bin"
ExecStart=$HOME/projects/OpenWebAnswer/venv/bin/python -m backend.main
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
sudo systemctl enable openwebanswr-backend
sudo systemctl start openwebanswr-backend

# Check status
sudo systemctl status openwebanswr-backend

# View logs
sudo journalctl -u openwebanswr-backend -f
```

### Step 2: Create Frontend Service

```bash
# Create service file
sudo tee /etc/systemd/system/openwebanswr-frontend.service > /dev/null << EOF
[Unit]
Description=OpenWebAnswer Frontend Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME/projects/OpenWebAnswer/frontend
ExecStart=/usr/bin/npm run preview
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
sudo systemctl enable openwebanswr-frontend
sudo systemctl start openwebanswr-frontend

# Check status
sudo systemctl status openwebanswr-frontend

# View logs
sudo journalctl -u openwebanswr-frontend -f
```

### Service Commands

```bash
# Start/Stop/Restart services
sudo systemctl start openwebanswr-backend
sudo systemctl stop openwebanswr-backend
sudo systemctl restart openwebanswr-backend

# Check status
sudo systemctl status openwebanswr-backend
sudo systemctl status openwebanswr-frontend

# View logs
sudo journalctl -u openwebanswr-backend -n 100 -f
sudo journalctl -u openwebanswr-frontend -n 100 -f

# Disable auto-start
sudo systemctl disable openwebanswr-backend
```

---

## Troubleshooting

### Python Not Found

**Problem**: `python: command not found`

**Solution**:
```bash
# Check if Python 3.11 is installed
python3.11 --version

# Create alias (temporary)
alias python=python3.11

# Make alias permanent (add to ~/.bashrc or ~/.zshrc)
echo "alias python=python3.11" >> ~/.bashrc
source ~/.bashrc
```

### Virtual Environment Issues

**Problem**: `venv/bin/activate: No such file or directory`

**Solution**:
```bash
# Recreate virtual environment
rm -rf venv
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### FAISS Installation Failed

**Problem**: FAISS compilation fails

**Solution**:
```bash
# Install missing development packages
sudo apt-get install -y python3.11-dev libopenblas-dev

# Reinstall FAISS
pip uninstall faiss-cpu -y
pip install --no-cache-dir faiss-cpu

# Or use conda (if installed)
conda install -c conda-forge faiss-cpu
```

### Port Already in Use

**Problem**: `Address already in use: ('0.0.0.0', 8000)`

**Solution**:
```bash
# Find process using port 8000
sudo lsof -i :8000

# Or
ss -tlnp | grep 8000

# Kill process (replace PID with actual number)
kill -9 <PID>

# Or use different port
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8001
```

### Database Lock Error

**Problem**: `database is locked` error

**Solution**:
```bash
# Check for SQLite locks
fuser storage/database.db

# Remove lock file (if exists)
rm -f storage/database.db-wal
rm -f storage/database.db-shm

# Or delete and recreate database
rm storage/database.db
python -c "from backend.database.init_db import init_database; init_database()"
```

### Frontend Build Errors

**Problem**: `npm install` fails

**Solution**:
```bash
# Clear npm cache
npm cache clean --force

# Reinstall dependencies
rm -rf node_modules package-lock.json
npm install

# Update npm
npm install -g npm@latest

# Try again
npm install
```

### Permission Denied

**Problem**: Permission denied when running commands

**Solution**:
```bash
# Make script executable
chmod +x venv/bin/activate

# Or run with python explicitly
python -m backend.main

# For systemd services, ensure correct user
sudo chown -R $USER:$USER ~/projects/OpenWebAnswer
```

### Embedding Model Download Issues

**Problem**: Model download timeout or insufficient disk space

**Solution**:
```bash
# Check disk space
df -h

# Pre-download model manually
python << 'EOF'
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
print("Model downloaded successfully")
EOF

# Or use smaller model in .env:
# EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2  (384 dim, 22MB)
# EMBEDDING_MODEL=all-MiniLM-L6-v2                        (384 dim)
```

### LLM API Errors

**Problem**: OpenAI/Anthropic API key not working

**Solution**:
```bash
# Verify API key in .env
grep API_KEY .env

# Test with environment variable
OPENAI_API_KEY=sk-... python -c "import openai; print(openai.Model.list())"

# Or use local Ollama instead
# Install from: https://ollama.ai
# Run: ollama serve
# Set in .env: LLM_PROVIDER=ollama
```

### Out of Memory

**Problem**: Process killed due to memory limits

**Solution**:
```bash
# Check available memory
free -h

# Reduce embedding batch size (edit backend config)
# Or use smaller model:
# EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Increase swap space (if needed)
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

---

## Performance Optimization

### Enable GPU Support (NVIDIA)

```bash
# Install CUDA toolkit
sudo apt-get install -y nvidia-cuda-toolkit

# Install NVIDIA Docker runtime
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-docker2

# Reinstall GPU-enabled packages
pip uninstall faiss-cpu torch -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install faiss-gpu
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

```bash
# Run maintenance (backend will do this automatically)
python -c "from backend.jobs.cleanup_scheduler import CleanupScheduler; cs = CleanupScheduler(); cs.vacuum_database()"

# Or manually with SQLite
sqlite3 storage/database.db "VACUUM;"
sqlite3 storage/database.db "ANALYZE;"
```

### Monitoring Performance

```bash
# Monitor system resources
top -b -n 1 | head -20

# Or use htop (more user-friendly)
sudo apt-get install -y htop
htop

# Monitor disk usage
du -sh storage/
du -sh storage/vector_store/

# Monitor network
iftop
nethogs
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
- **Documentation**: Check `/docs/` and [README.md](../README.md)
- **API Documentation**: http://localhost:8000/docs (when running)
- **Logs**: Check `logs/` directory for detailed information

---

**Last Updated**: December 13, 2025 (Phase 7: Final Verification)
**Version**: 1.0.0
