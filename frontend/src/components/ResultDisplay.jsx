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

  const handleFollowupClick = (followupQuestion) => {
    // Dispatch custom event for the parent component to handle
    const event = new CustomEvent('followup-click', { 
      detail: followupQuestion,
      bubbles: true,
      cancelable: true
    });
    window.dispatchEvent(event);
  };

  const handleCopyToClipboard = () => {
    navigator.clipboard.writeText(result.answer);
  };

  const handleLike = () => {
    console.log('Liked answer:', result.id);
  };

  const handleDislike = () => {
    console.log('Disliked answer:', result.id);
  };

  const handleShare = () => {
    if (navigator.share) {
      navigator.share({
        title: result.question,
        text: result.answer,
      });
    } else {
      console.log('Share not supported');
    }
  };

  return (
    <div className="result-container success">
      {/* Question Display */}
      <div className="message message-question">
        <p>{result.question}</p>
      </div>

      {/* Answer Display */}
      <div className="message message-answer">
        <div className="answer-content">
          <ReactMarkdown>{result.answer}</ReactMarkdown>
        </div>
        
        <div className="answer-meta">
          <span className="response-time">⏱ {responseTimeSeconds}s</span>
          {result.cache_hit && (
            <span className="cache-badge">✓ Cached</span>
          )}
          {result.mode && (
            <span className="result-mode">{result.mode}</span>
          )}
        </div>

        {/* Message Actions */}
        <div className="message-actions">
          <button 
            className="action-btn like-btn" 
            onClick={handleLike}
            title="Like this response"
            aria-label="Like"
          >
            👍
          </button>
          <button 
            className="action-btn dislike-btn" 
            onClick={handleDislike}
            title="Dislike this response"
            aria-label="Dislike"
          >
            👎
          </button>
          <button 
            className="action-btn share-btn" 
            onClick={handleShare}
            title="Share this response"
            aria-label="Share"
          >
            🔗
          </button>
          <button 
            className="action-btn copy-btn" 
            onClick={handleCopyToClipboard}
            title="Copy to clipboard"
            aria-label="Copy"
          >
            📋
          </button>
          <button 
            className="action-btn refresh-btn" 
            title="Regenerate response"
            aria-label="Refresh"
          >
            🔄
          </button>
        </div>

        {/* Followup Questions */}
        {result.followups && result.followups.length > 0 && (
          <div className="followups-section">
            <div className="followups-label">Related questions:</div>
            <div className="followups-list">
              {result.followups.map((followup, index) => (
                <button
                  key={index}
                  className="followup-btn"
                  onClick={() => handleFollowupClick(followup)}
                  type="button"
                >
                  {followup}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Sources Section */}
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
                  {source.quality_score && (
                    <span className="quality-score">
                      {(source.quality_score * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
                {source.snippet && (
                  <p className="source-snippet">{source.snippet}</p>
                )}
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
