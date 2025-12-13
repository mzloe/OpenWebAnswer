import ReactMarkdown from 'react-markdown';
import '../styles/components.css';

export const ConversationHistory = ({ items = [] }) => {
  if (!items || items.length === 0) {
    return null;
  }

  return (
    <div className="conversation-history">
      {items.map((item) => {
        const responseTimeSeconds = (item.response_time_ms / 1000).toFixed(2);
        
        return (
          <div key={item.id} className="conversation-item">
            {/* Question */}
            <div className="message message-question">
              <p>{item.question}</p>
            </div>

            {/* Answer */}
            <div className="message message-answer">
              <div className="answer-content">
                <ReactMarkdown>{item.answer}</ReactMarkdown>
              </div>
              
              <div className="answer-meta">
                <span className="response-time">⏱ {responseTimeSeconds}s</span>
                {item.cache_hit && (
                  <span className="cache-badge">✓ Cached</span>
                )}
                {item.mode && (
                  <span className="result-mode">{item.mode}</span>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default ConversationHistory;
