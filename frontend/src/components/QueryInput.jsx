import { useState } from 'react';
import '../styles/components.css';

export const QueryInput = ({ onSubmit, loading = false }) => {
  const [question, setQuestion] = useState('');
  const [mode, setMode] = useState('realtime');
  const [topK, setTopK] = useState(3);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (question.trim()) {
      onSubmit(question, mode, topK);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && e.ctrlKey && question.trim()) {
      handleSubmit(e);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="query-input-form">
      <div className="query-input-container">
        <div className="query-input-field">
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask any question... (Press Ctrl+Enter to search)"
            className="query-input"
            disabled={loading}
            rows="3"
            maxLength="2000"
          />
          <div className="input-char-count">
            {question.length} / 2000
          </div>
        </div>

        <div className="query-controls">
          <div className="control-group">
            <label htmlFor="mode-select">Mode:</label>
            <select
              id="mode-select"
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              disabled={loading}
              className="mode-select"
            >
              <option value="realtime">Real-time Search</option>
              <option value="cached">Cached Only</option>
              <option value="hybrid">Hybrid (Smart)</option>
            </select>
          </div>

          <div className="control-group">
            <label htmlFor="top-k-input">Results:</label>
            <input
              id="top-k-input"
              type="number"
              min="1"
              max="20"
              value={topK}
              onChange={(e) => setTopK(parseInt(e.target.value) || 3)}
              disabled={loading}
              className="top-k-input"
            />
          </div>

          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="search-button"
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>
      </div>
    </form>
  );
};

export default QueryInput;
