import ReactMarkdown from 'react-markdown';
import '../styles/components.css';

export const ResultDisplay = ({ result, loading, error }) => {
  if (loading) {
    return (
      <div className="result-container loading">
        <div className="spinner"></div>
        <p>Searching the web and generating answer...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="result-container error">
        <h3>Error</h3>
        <p>{error}</p>
      </div>
    );
  }

  if (!result) {
    return null;
  }

  const responseTimeSeconds = (result.response_time_ms / 1000).toFixed(2);

  return (
    <div className="result-container success">
      <div className="result-header">
        <h2>Answer</h2>
        <div className="result-meta">
          <span className="response-time">⏱ {responseTimeSeconds}s</span>
          {result.cache_hit && (
            <span className="cache-badge">✓ Cached</span>
          )}
          <span className="result-mode">{result.mode}</span>
        </div>
      </div>

      <div className="result-answer">
        <ReactMarkdown>{result.answer}</ReactMarkdown>
      </div>

      {result.sources && result.sources.length > 0 && (
        <div className="sources-section">
          <h3>Sources ({result.sources.length})</h3>
          <div className="sources-list">
            {result.sources.map((source, index) => (
              <a
                key={index}
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="source-item"
              >
                <div className="source-header">
                  <h4>{source.title || source.url}</h4>
                  <span className="relevance-score">
                    {(source.relevance_score * 100).toFixed(0)}%
                  </span>
                </div>
                <p className="source-snippet">{source.snippet}</p>
                <p className="source-url">{source.url}</p>
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ResultDisplay;
