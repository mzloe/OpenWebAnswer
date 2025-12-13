# macOS Setup Guide

Complete step-by-step guide for setting up OpenWebAnswer on macOS (Intel and Apple Silicon).

## System Requirements

### Minimum Requirements

- **macOS**: 10.15 (Catalina) or later
- **Python**: 3.9 or 3.11+ (recommended: 3.11.x)
- **Node.js**: 16+ (for frontend development)
- **RAM**: 4GB minimum (8GB+ recommended)
- **Storage**: 5GB free space minimum (10GB+ for vector store)
- **Processor**: Intel or Apple Silicon (M1/M2/M3)

### Optional

- **Docker Desktop for Mac**: For containerized deployment
- **Git**: For version control
- **Xcode Command Line Tools**: For compilation of certain packages

## Prerequisites Installation

### 1. Install Xcode Command Line Tools

```bash
xcode-select --install
```

Wait for completion (this may take 10-15 minutes).

### 2. Install Homebrew (if not already installed)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Add Homebrew to PATH (Apple Silicon):

```bash
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
source ~/.zprofile
```

### 3. Install Python 3.11

```bash
# Install Python 3.11
brew install python@3.11

# Verify installation
python3.11 --version

# Create alias for easier use
echo 'alias python=python3.11' >> ~/.zprofile
source ~/.zprofile
```

### 4. Install Node.js

```bash
# Install Node.js 18+ (LTS recommended)
brew install node

# Verify installation
node --version
npm --version
```

### 5. Install Required System Dependencies

```bash
# Install system libraries needed for some Python packages
brew install libomp openblas  # For numerical libraries
brew install sqlite3          # For database support
```

## Project Setup

### 1. Clone the Repository

```bash
# Navigate to desired location
cd ~/Projects  # or your preferred directory

# Clone the repository
git clone https://github.com/yourusername/OpenWebAnswer.git
cd OpenWebAnswer

# Verify the directory structure
ls -la
```

### 2. Create Python Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate

# You should see (venv) prefix in your terminal
# Verify Python in venv
which python
python --version
```

### 3. Install Python Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install required packages
pip install -r requirements.txt

# This includes:
# - FastAPI & Uvicorn
# - SQLAlchemy & SQLite
# - FAISS (vector similarity search)
# - Sentence Transformers
# - OpenAI, Anthropic clients
# - APScheduler
# - And other dependencies

# Verify installation
pip list | grep -E "fastapi|faiss|sentence-transformers"
```

### 4. Install Frontend Dependencies

```bash
# Navigate to frontend directory
cd frontend

# Install npm dependencies
npm install

# Verify installation
npm list | head -20

# Return to project root
cd ..
```

## Configuration

### 1. Create Environment File

```bash
# Copy example environment file
cp .env.example .env

# Edit the configuration
nano .env
```

### 2. Configure API Keys

Edit `.env` and set the following:

```bash
# LLM Configuration (at least one required, others optional)
# OpenAI
OPENAI_API_KEY=sk-...

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Ollama (local, no key needed)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# HuggingFace (optional)
HUGGINGFACE_API_KEY=hf_...

# Search Engine Configuration
# DuckDuckGo (default, free, no key needed)
SEARCH_ENGINE=duckduckgo

# Alternative: Google Custom Search
# SEARCH_ENGINE=google_custom_search
# GOOGLE_SEARCH_API_KEY=your_key
# GOOGLE_SEARCH_ENGINE_ID=your_cx

# Database
DATABASE_URL=sqlite:///./storage/metadata/openwebanswer.db

# Logging
LOG_LEVEL=INFO
```

### 3. Initialize Database

```bash
# Create necessary directories
mkdir -p storage/metadata
mkdir -p storage/vector_store
mkdir -p logs

# Initialize the database schema
python -c "from backend.database.init_db import init_db; init_db()"

# Verify database was created
ls -la storage/metadata/openwebanswer.db
```

### 4. Download Embedding Model

This is required for semantic search:

```bash
# Download and cache the embedding model
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# This downloads ~90MB and caches it locally
# On first run, this may take 1-2 minutes
```

## Running the Application

### Option 1: Manual Development Setup (Recommended for Development)

**Terminal 1 - Backend:**

```bash
# Activate virtual environment
source venv/bin/activate

# Start the FastAPI server
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Expected output:
# Uvicorn running on http://0.0.0.0:8000
# Logs will show "Startup complete"
```

**Terminal 2 - Frontend:**

```bash
# In new terminal, activate venv
source venv/bin/activate

# Navigate to frontend directory
cd frontend

# Start development server
npm run dev

# Expected output:
# VITE v... ready in ... ms
# ➜  Local: http://localhost:5173/
```

**Access the Application:**

- Frontend UI: [http://localhost:5173](http://localhost:5173)
- API Docs (Swagger): [http://localhost:8000/docs](http://localhost:8000/docs)
- API Docs (ReDoc): [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Option 2: Using Python Built-in Server

```bash
# Activate venv
source venv/bin/activate

# Run the server
python -m uvicorn backend.main:app --port 8000

# Then in another terminal:
cd frontend && npm run dev
```

### Option 3: Docker Setup

```bash
# Install Docker Desktop for Mac if not already installed
# Download from: https://www.docker.com/products/docker-desktop

# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop containers
docker-compose down
```

## Using macOS Services (Optional)

### Using launchd for Background Services

You can create launchd agents to run the services automatically at login.

**Create Backend Service:**

```bash
mkdir -p ~/Library/LaunchAgents

cat > ~/Library/LaunchAgents/local.openwebanswer.backend.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>local.openwebanswer.backend</string>
    <key>Program</key>
    <string>/usr/bin/python3.11</string>
    <key>ProgramArguments</key>
    <array>
        <string>-m</string>
        <string>uvicorn</string>
        <string>backend.main:app</string>
        <string>--port</string>
        <string>8000</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/YOUR_USERNAME/OpenWebAnswer</string>
    <key>StandardOutPath</key>
    <string>/Users/YOUR_USERNAME/Library/Logs/openwebanswer-backend.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/YOUR_USERNAME/Library/Logs/openwebanswer-backend.log</string>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
EOF

# Load the service
launchctl load ~/Library/LaunchAgents/local.openwebanswer.backend.plist

# Verify it's running
launchctl list | grep openwebanswer
```

**To stop the service:**

```bash
launchctl unload ~/Library/LaunchAgents/local.openwebanswer.backend.plist
```

## Performance Optimization

### For Apple Silicon (M1/M2/M3)

Most packages are now native, but some tips:

```bash
# Ensure you're using native Python (not x86_64)
python -c "import platform; print(platform.machine())"
# Should output: arm64

# If needed, you can check Rosetta translation is not happening
arch
# Should output: arm64
```

### Memory and CPU Settings

```bash
# Monitor resource usage while running
top -l 1 | grep "PhysMem"

# For memory-constrained systems, limit FAISS parallelization
export OMP_NUM_THREADS=2  # Reduce from default (all cores)
```

### Disabling Unnecessary Features

In `.env`:

```bash
# Disable analytics if not needed
ENABLE_ANALYTICS=false

# Disable caching for development
ENABLE_CACHING=false
```

## Troubleshooting

### Python Installation Issues

**Problem**: Python command not found or wrong version

```bash
# Verify brew installation
brew list python@3.11

# If missing, reinstall
brew reinstall python@3.11

# Create symlink if needed
ln -sf /opt/homebrew/opt/python@3.11/bin/python3.11 /usr/local/bin/python
```

**Problem**: Virtual environment not activating

```bash
# Ensure you're in the correct directory
pwd  # Should show OpenWebAnswer directory

# Try creating a new venv
rm -rf venv
python3.11 -m venv venv
source venv/bin/activate
```

### Dependency Issues

**Problem**: `ModuleNotFoundError` when running

```bash
# Verify venv is activated
which python
# Should show path with /venv/

# Reinstall dependencies
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

**Problem**: FAISS installation fails

```bash
# For Apple Silicon:
conda install faiss-cpu -c conda-forge
# OR
pip install faiss-cpu

# For Intel Mac:
pip install faiss-cpu
```

**Problem**: Sentence Transformers slow to download

```bash
# Download model in advance
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Model is cached in ~/.cache/huggingface/
# Set custom cache directory if needed:
export HF_HOME=/path/to/cache
```

### Frontend Issues

**Problem**: npm packages fail to install

```bash
# Clear npm cache
npm cache clean --force

# Delete package-lock and reinstall
cd frontend
rm -rf node_modules package-lock.json
npm install
```

**Problem**: Port 5173 already in use

```bash
# Kill process on port 5173
lsof -ti:5173 | xargs kill -9

# Or use different port
npm run dev -- --port 5174
```

### Backend Issues

**Problem**: Port 8000 already in use

```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Or use different port
python -m uvicorn backend.main:app --port 8001
```

**Problem**: Database locked error

```bash
# SQLite can have locking issues in rare cases
# Remove the database and reinitialize:
rm storage/metadata/openwebanswer.db
python -c "from backend.database.init_db import init_db; init_db()"
```

**Problem**: No search results returned

```bash
# Verify internet connectivity
curl https://www.google.com

# Test the search engine
python -c "from search_fetch.search_engine import execute_search; print(execute_search('test'))"

# Check .env has SEARCH_ENGINE configured
grep SEARCH_ENGINE .env

# DuckDuckGo requires no configuration, but has rate limits
# If hitting rate limits, use Google Custom Search or add delays
```

### Embedding Model Issues

**Problem**: Embedding model download fails

```bash
# Check internet connectivity
ping huggingface.co

# Try with custom cache directory
HF_HOME=/tmp/hf python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Check disk space
df -h  # Ensure 1GB+ free
```

**Problem**: OOM (Out of Memory) during embeddings

```bash
# Reduce batch size in backend config
# This is in backend/core/config.py

# Alternatively, set environment variable
export EMBEDDING_BATCH_SIZE=32  # Default is often 128
```

## Performance Monitoring

### Check Running Services

```bash
# Check backend is running
curl http://localhost:8000/health

# Check frontend is served
curl http://localhost:5173

# Check database is responsive
sqlite3 storage/metadata/openwebanswer.db "SELECT COUNT(*) FROM documents;"
```

### Monitor Logs

```bash
# Backend logs (if redirected)
tail -f logs/app.log

# Check system resources
top -l 1 -o %MEM

# Check network activity
netstat -an | grep ESTABLISHED
```

## Additional Resources

For detailed information on specific topics, see:

- [Architecture Guide](ARCHITECTURE.md) - System design and data flow
- [API Documentation](API.md) - REST API reference with examples
- [Database Schema](DATABASE.md) - SQLite schema and relationships
- [Development Guide](DEVELOPMENT.md) - Contributing and development workflow
- [Main README](../README.md) - Project overview and quick start

## macOS Specific Tips

### Terminal Improvements

For a better development experience:

```bash
# Install iTerm2 (optional but recommended)
brew install iterm2

# Install Oh My Zsh for better shell experience
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"

# Add useful aliases to ~/.zshrc
echo 'alias venv="source venv/bin/activate"' >> ~/.zshrc
echo 'alias deactivate="deactivate"' >> ~/.zshrc
echo 'alias serve-frontend="cd frontend && npm run dev && cd .."' >> ~/.zshrc
```

### File System Performance

macOS uses APFS which is efficient for this project. No special configuration needed, but keep an eye on:

```bash
# Check file system health
diskutil info /
```

### Power Management

For development on laptops:

```bash
# Set lower CPU frequency during long runs (reduces heat)
# This is in System Preferences > Battery > Power Adapter

# Or use Homebrew package:
brew install coretemp
```

## Getting Help

If you encounter issues not covered here:

1. Check the [Troubleshooting Guide](TROUBLESHOOTING.md)
2. Review backend logs: `logs/app.log`
3. Check API responses: `curl http://localhost:8000/health`
4. Search GitHub issues in the project repository
5. Check macOS-specific discussions in the project

## Next Steps

After successful setup:

1. **Explore the UI**: Visit [http://localhost:5173](http://localhost:5173)
2. **Test API**: Try endpoints in [Swagger UI](http://localhost:8000/docs)
3. **Read Documentation**: Check [docs/README.md](README.md) for guides
4. **Configure LLM**: Add your preferred LLM API keys in `.env`
5. **Customize Settings**: Edit `backend/core/config.py` as needed

Happy searching! 🚀
