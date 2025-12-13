import { useState } from 'react';
import '../styles/components.css';

export const QueryInput = ({ onSubmit, loading = false }) => {
  const [question, setQuestion] = useState('');
  const [model, setModel] = useState('huggingface');
  const [topK, setTopK] = useState(3);

  const models = [
    { value: 'huggingface', label: 'Smart' },
    { value: 'openai', label: 'GPT-4' },
    { value: 'anthropic', label: 'Claude' },
  ];

  const handleSubmit = (e) => {
    e.preventDefault();
    if (question.trim()) {
      onSubmit(question, 'realtime', topK);
      setQuestion('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (question.trim()) {
        handleSubmit(e);
      }
    }
  };

  return (
    <form onSubmit={handleSubmit} className="input-wrapper">
      <div className="input-field-group">
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Message OpenWebAnswer..."
          className="input-field"
          disabled={loading}
          maxLength="2000"
          rows="1"
        />
      </div>

      <div className="input-controls">
        <select
          value={topK}
          onChange={(e) => setTopK(parseInt(e.target.value))}
          disabled={loading}
          className="sources-selector"
          title="Number of sources to search from"
        >
          <option value={1}>1 source</option>
          <option value={3}>3 sources</option>
          <option value={5}>5 sources</option>
          <option value={10}>10 sources</option>
        </select>

        <select
          value={model}
          onChange={(e) => setModel(e.target.value)}
          disabled={loading}
          className="model-selector"
        >
          {models.map((m) => (
            <option key={m.value} value={m.value}>
              {m.label}
            </option>
          ))}
        </select>

        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="submit-button"
        >
          {loading ? '...' : '→'}
        </button>
      </div>
    </form>
  );
};

export default QueryInput;
