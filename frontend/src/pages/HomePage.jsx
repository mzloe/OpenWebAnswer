import { useEffect } from 'react';
import QueryInput from '../components/QueryInput';
import ResultDisplay from '../components/ResultDisplay';
import useQuery from '../hooks/useQuery';
import { queryApi } from '../services/api';
import '../styles/global.css';

export const HomePage = () => {
  const { result, loading, error, submit, reset } = useQuery();

  useEffect(() => {
    // Check API health on mount
    queryApi.health()
      .then((health) => console.log('API healthy:', health))
      .catch((err) => console.error('API health check failed:', err));
  }, []);

  const handleQuery = (question, mode, topK) => {
    submit(question, mode, topK);
  };

  return (
    <div className="home-page">
      <header className="app-header">
        <div className="header-content">
          <h1 className="app-title">🌐 OpenWebAnswer</h1>
          <p className="app-subtitle">
            Real-time answers powered by web search and AI
          </p>
        </div>
      </header>

      <main className="main-content">
        <div className="container">
          <section className="hero-section">
            <h2>Ask Anything</h2>
            <p>
              Get instant answers from across the web using AI. 
              Choose your search mode for the perfect balance of speed and freshness.
            </p>
          </section>

          <section className="query-section">
            <QueryInput onSubmit={handleQuery} loading={loading} />
          </section>

          <section className="results-section">
            <ResultDisplay result={result} loading={loading} error={error} />
          </section>
        </div>
      </main>

      <footer className="app-footer">
        <p>
          © 2025 OpenWebAnswer • 
          <a href="/privacy">Privacy</a> • 
          <a href="https://github.com/username/OpenWebAnswer" target="_blank" rel="noopener noreferrer">
            GitHub
          </a>
        </p>
      </footer>
    </div>
  );
};

export default HomePage;
