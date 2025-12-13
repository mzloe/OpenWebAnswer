import { useEffect, useState, useRef } from 'react';
import QueryInput from '../components/QueryInput';
import HistorySidebar from '../components/HistorySidebar';
import useQuery from '../hooks/useQuery';
import { queryApi } from '../services/api';
import '../styles/global.css';

export const HomePage = () => {
  const { 
    conversations, 
    currentConversationId, 
    currentMessages, 
    loading, 
    error, 
    submit, 
    createNewConversation,
    switchConversation,
    deleteConversation
  } = useQuery();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const messagesEndRef = useRef(null);

  // Initialize with first conversation on mount
  useEffect(() => {
    if (!currentConversationId && Object.keys(conversations).length === 0) {
      createNewConversation();
    }
  }, [currentConversationId, conversations, createNewConversation]);

  useEffect(() => {
    // Check API health on mount
    queryApi.health()
      .then((health) => console.log('API healthy:', health))
      .catch((err) => console.error('API health check failed:', err));
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [currentMessages]);

  const handleQuery = (question, mode, topK) => {
    submit(question, mode, topK);
  };

  const handleSelectConversation = (conversationId) => {
    switchConversation(conversationId);
  };

  const handleNewConversation = () => {
    createNewConversation();
  };

  const handleDeleteConversation = (conversationId) => {
    deleteConversation(conversationId);
  };

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <button
            className="sidebar-toggle"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            title="Toggle sidebar"
          >
            ☰
          </button>
          <h1 className="app-title">🌐 OpenWebAnswer</h1>
        </div>
        <div className="header-right">
          <button className="invite-btn">
            👥 Invite
          </button>
        </div>
      </header>

      <div className="main-wrapper">
        <HistorySidebar
          conversations={conversations}
          currentConversationId={currentConversationId}
          onSelectConversation={handleSelectConversation}
          onDeleteConversation={handleDeleteConversation}
          onNewConversation={handleNewConversation}
          isOpen={sidebarOpen}
        />

        <div className="main-content">
          <div className="chat-area">
            <div className="messages-container">
              {currentMessages && currentMessages.length === 0 && !loading && (
                <div className="empty-state">
                  <div className="empty-state-icon">🤖</div>
                  <h2>Ask me anything</h2>
                  <p>Get instant answers from across the web using AI</p>
                </div>
              )}

              {currentMessages && currentMessages.map((message) => (
                <div key={message.id}>
                  {message.type === 'user' && (
                    <div className="message user">
                      <div className="message-bubble user">
                        <div className="message-content">
                          {message.content}
                        </div>
                      </div>
                    </div>
                  )}

                  {message.type === 'ai' && (
                    <div className="message ai">
                      <div className="message-bubble ai">
                        <div className="message-content">
                          {message.content}
                        </div>

                        {/* Sources Section */}
                        {message.sources && message.sources.length > 0 && (
                          <div className="message-sources">
                            <div className="sources-header">📚 Sources</div>
                            <div className="sources-list">
                              {message.sources.map((source, idx) => (
                                <a
                                  key={`${message.id}-source-${idx}-${source.url || idx}`}
                                  href={source.url || source.link || '#'}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="source-item"
                                  title={source.title || source.url || source.link}
                                >
                                  <span className="source-icon">🔗</span>
                                  <span className="source-title">{source.title || source.url || source.link}</span>
                                </a>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Followup Questions */}
                        {message.followups && message.followups.length > 0 && (
                          <div className="message-followups">
                            <div className="followups-header">Follow-up questions</div>
                            <div className="followups-list">
                              {message.followups.map((followup, idx) => (
                                <button
                                  key={`${message.id}-followup-${idx}`}
                                  className="followup-btn"
                                  onClick={() => handleQuery(followup, 'realtime', 3)}
                                  title={followup}
                                >
                                  <span className="followup-icon">→</span>
                                  <span className="followup-text">{followup}</span>
                                </button>
                              ))}
                            </div>
                          </div>
                        )}

                        <div className="message-actions">
                          <button className="action-btn" title="Like">👍</button>
                          <button className="action-btn" title="Dislike">👎</button>
                          <button className="action-btn" title="Share">🔗</button>
                          <button className="action-btn" title="Copy">📋</button>
                          <button className="action-btn" title="Refresh">🔄</button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ))}

              {loading && (
                <div className="message ai">
                  <div className="message-bubble ai">
                    <div className="message-content">
                      ⏳ Searching the web and generating answer...
                    </div>
                  </div>
                </div>
              )}

              {error && (
                <div className="message ai">
                  <div className="message-bubble ai" style={{ color: '#ef4444' }}>
                    <div className="message-content">
                      ❌ Error: {error}
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            <div className="input-section">
              <div className="input-container">
                <QueryInput onSubmit={handleQuery} loading={loading} />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default HomePage;
