# 🔧 Troubleshooting Guide

Common issues and their solutions for OpenWebAnswer.

---

## Installation & Setup

### Python Version Issues

**Error**: `SyntaxError: invalid syntax` or version-related errors

**Solution**:
```bash
# Check Python version
python --version    # Must be 3.9+

# Use python3 explicitly on Linux/Mac
python3 -m venv venv
source venv/bin/activate
python3 -m pip install -r requirements.txt
```

---

### FAISS Installation Failed

**Error**: `No module named 'faiss'` or ImportError

**Solutions**:
```bash
# CPU version (recommended for most users)
pip install faiss-cpu

# GPU version (if you have NVIDIA CUDA)
pip install faiss-gpu

# If GPU fails, use CPU version instead
pip uninstall faiss-gpu
pip install faiss-cpu
```

**Note**: FAISS has platform-specific requirements. On M1/M2 Macs, use conda:
```bash
conda install -c pytorch faiss-cpu
```

---

### Permission Denied Errors

**Error**: `Permission denied: './storage/metadata/openwebanswer.db'`

**Solutions**:
```bash
# Fix file permissions (Linux/Mac)
chmod 644 ./storage/metadata/openwebanswer.db
chmod 755 ./storage/metadata/

# On Windows, check file/folder properties and enable write access
# Or run PowerShell as Administrator
```

---

## Database Issues

### "database is locked"

**Cause**: Multiple Python processes accessing the same SQLite database simultaneously

**Solutions**:

1. **Check running processes**:
```bash
# Windows
tasklist | findstr python

# Linux/Mac
ps aux | grep python
```

2. **Kill conflicting processes**:
```bash
# Windows
taskkill /F /IM python.exe

# Linux/Mac (graceful)
pkill -f "backend.main"
```

3. **Increase timeout** in `.env`:
```
SQLALCHEMY_POOL_TIMEOUT=30
```

4. **Use connection pooling** (in code):
```python
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=5,
    max_overflow=10
)
```

---

### "no such table"

**Cause**: Database not initialized

**Solution**:
```bash
python -m backend.database.init_db
```

---

### Database Corruption

**Symptoms**: Random crashes, data loss, or "database disk image is malformed"

**Recovery**:
```bash
# Backup corrupted database
mv ./storage/metadata/openwebanswer.db ./storage/metadata/openwebanswer.db.corrupt

# Reinitialize
python -m backend.database.init_db

# Check what was lost
sqlite3 ./storage/metadata/openwebanswer.db.corrupt "SELECT COUNT(*) FROM queries"
```

---

## Vector Store (FAISS) Issues

### FAISS Index Corrupted

**Error**: `RuntimeError: Error in readIndexData` or index loading fails

**Solution**:
```bash
# Delete corrupted index
rm -f ./storage/vector_store/index.faiss
rm -f ./storage/vector_store/metadata.json

# Rebuild from scratch (will re-embed documents)
python -c "from indexer.indexer import Indexer; indexer.rebuild_index()"
```

---

### FAISS Index Too Large

**Error**: Out of memory when loading index, or index takes too long to search

**Causes**: Too many documents indexed

**Solutions**:
1. **Limit documents**: Delete old cached documents
   ```sql
   DELETE FROM documents WHERE created_at < datetime('now', '-30 days');
   ```

2. **Rebuild index** with fewer documents:
   ```bash
   rm ./storage/vector_store/index.faiss
   python -m backend.database.init_db
   ```

3. **Use approximate index** (faster, less memory):
   - Edit `indexer/vector_store.py` to use `IndexIVFFlat` instead of `IndexFlatL2`

---

## API & Backend Issues

### Backend Won't Start

**Error**: `Address already in use` when starting backend

**Solution**:
```bash
# Kill process using port 8000
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -i :8000
kill -9 <PID>

# Or use different port
python -m uvicorn backend.main:app --port 8001
```

---

### CORS Errors in Frontend

**Error**: `Access to XMLHttpRequest has been blocked by CORS policy`

**Solution** - Check `backend/main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Update allowed origins in `.env`:
```
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

---

### Slow API Responses

**Cause**: Could be web search, LLM generation, or cache miss

**Debug**:
```python
# Add timing logs in logs/ directory
tail -f ./logs/application.log | grep response_time

# Check cache hit rate
curl http://localhost:8000/api/analytics/insights
```

**Solutions**:
1. **Check cache hit rate** - if < 60%, implement vector cache semantics
2. **Optimize LLM** - use faster model (gpt-3.5-turbo vs gpt-4)
3. **Use Ollama locally** - avoid API latency

---

## LLM Integration Issues

### OpenAI API Errors

**Error**: `Invalid API key` or `AuthenticationError`

**Solutions**:
1. **Check API key**:
   ```bash
   # Verify in .env
   echo $OPENAI_API_KEY
   
   # Test directly
   curl https://api.openai.com/v1/models \
     -H "Authorization: Bearer $OPENAI_API_KEY"
   ```

2. **Check account status**: Visit https://platform.openai.com/account/

3. **Check quota**: Ensure you have credits/subscription

---

### Anthropic (Claude) Not Working

**Error**: `API key not found` or model not available

**Solution**:
```bash
# Get API key from https://console.anthropic.com
export ANTHROPIC_API_KEY=sk-ant-...

# Verify
python -c "from llm_interface.llm_engine import AnthropicEngine; AnthropicEngine()"
```

---

### Ollama Not Connecting

**Error**: `Connection refused` or `No route to host`

**Solutions**:
1. **Check Ollama is running**:
   ```bash
   curl http://localhost:11434/api/tags
   ```

2. **Start Ollama** (if not running):
   ```bash
   # macOS/Linux
   ollama serve
   
   # Windows: Download from https://ollama.ai
   ```

3. **Check model available**:
   ```bash
   ollama list
   ollama pull mistral  # Download if needed
   ```

---

## Search Engine Issues

### Search Returns No Results

**Error**: Empty search results from DuckDuckGo/Google

**Causes**:
- Search engine API rate limited
- Query too specific
- Network connectivity issues

**Solutions**:
```python
# Try different search engine
SEARCH_ENGINE=google  # instead of duckduckgo
GOOGLE_API_KEY=...

# Or use Brave
SEARCH_ENGINE=brave
BRAVE_API_KEY=...
```

---

### Content Fetching Failures

**Error**: Many documents fail to fetch

**Causes**:
- Website blocks scraping (robots.txt, User-Agent)
- Network timeouts
- SSL certificate issues

**Solutions**:
```python
# In search_fetch/fetcher.py, add headers
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

# Increase timeout
response = self.fetcher.fetch_page(url, timeout=30)
```

---

## Frontend Issues

### Frontend Won't Load

**Error**: Blank page or connection refused

**Solutions**:
```bash
# Check frontend is running
npm run dev  # Should be at http://localhost:5173 or 3000

# Check backend is accessible
curl http://localhost:8000/api/qa
```

---

### API Calls Fail from Frontend

**Error**: 404 or connection errors

**Debug**:
1. **Check backend URL** in `frontend/src/services/api.js`:
   ```javascript
   const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";
   ```

2. **Check CORS headers** in browser console (F12)

3. **Verify backend running**: `curl http://localhost:8000/docs`

---

## Performance Issues

### Slow Response Times

**Debug steps**:
```bash
# 1. Check logs
tail -f ./logs/application.log

# 2. Check if cache is working
curl http://localhost:8000/api/analytics/insights

# 3. Check FAISS search time
# In logs: "Vector similarity search: XXXms"

# 4. Check LLM generation time
# In logs: "LLM response: XXXms"
```

**Common causes**:
- **Web search slow** (20s): Use faster engine or cache
- **LLM slow** (5-10s): Use faster model
- **Vector search slow** (>100ms): Rebuild FAISS index

---

### High Memory Usage

**Cause**: Large FAISS index or many documents in memory

**Solutions**:
```bash
# Check memory usage
ps aux | grep python

# Delete old documents
sqlite3 ./storage/metadata/openwebanswer.db \
  "DELETE FROM documents WHERE created_at < datetime('now', '-7 days')"

# Rebuild indexes
python -m backend.database.init_db
rm ./storage/vector_store/index.faiss
```

---

## Runtime Issues (Post-Deployment)

### FAISS Memory Mapping Warning

**Error**: `FAISS WARNING: Couldn't load index with memory mapping enabled`

**Status**: ✅ Non-blocking (graceful fallback to standard loading)

**Impact**: No performance impact for current index sizes (<100K vectors)

**Solution**: This is expected behavior on systems without memory mapping support. The index loads normally without it.

---

### Analytics Tracking Schema Mismatch

**Error**: Analytics tracking skipped (QueryAnalytics uses query_id, not query_hash)

**Status**: ✅ Known limitation (disabled in Phase 7, pending redesign)

**Impact**: Analytics still collects logs, database writes temporarily disabled until schema is properly redesigned

**Solution**: Monitor `backend/analytics/tracker.py` calls to `create_or_update_analytics()` - these are intentionally commented out pending proper schema migration

---

## Logging & Debugging

### Enable Debug Logging

**.env configuration**:
```
LOG_LEVEL=DEBUG
DEBUG=true
```

### View Logs

```bash
# Real-time logs
tail -f ./logs/application.log

# Search logs
grep "error" ./logs/application.log
grep "cache_hit" ./logs/application.log

# With timestamps
grep "2024-" ./logs/application.log | tail -20
```

---

## Getting Help

If none of these solutions work:

1. **Check existing issues**: https://github.com/yourusername/OpenWebAnswer/issues
2. **View logs**: `tail -f ./logs/application.log`
3. **Enable debug mode** and reproduce error
4. **Create issue** with:
   - Error message
   - Steps to reproduce
   - Logs (with sensitive info removed)
   - Your environment (Python version, OS, etc.)

---

**Last Updated**: December 13, 2025 (Phase 7: Production Verification)
