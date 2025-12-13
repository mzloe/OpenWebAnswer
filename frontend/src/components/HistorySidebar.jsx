import '../styles/components.css';

export const HistorySidebar = ({ 
  conversations = {}, 
  currentConversationId = null,
  onSelectConversation, 
  onDeleteConversation,
  onNewConversation, 
  isOpen = true 
}) => {
  if (!isOpen) {
    return null;
  }

  const conversationList = Object.values(conversations).sort((a, b) => 
    new Date(b.createdAt) - new Date(a.createdAt)
  );

  // Group conversations by date
  const groupedConversations = groupConversationsByDate(conversationList);

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="sidebar-logo">💬</div>
        <h2 className="sidebar-title">OpenWebAnswer</h2>
      </div>

      <nav className="sidebar-nav">
        <button className="nav-item" onClick={onNewConversation}>
          <span className="nav-item-icon">+</span>
          <span>New conversation</span>
        </button>
      </nav>

      <div className="conversations-section">
        <div className="conversations-header">Conversations</div>
        <div className="conversations-list">
          {conversationList.length === 0 ? (
            <div className="empty-conversations-message">
              No conversations yet. Start a new one!
            </div>
          ) : (
            Object.entries(groupedConversations).map(([timeLabel, items]) => (
              <div key={timeLabel} className="conversation-group">
                <div className="conversation-group-label">{timeLabel}</div>
                {items.map((conversation) => (
                  <div key={conversation.id} className="conversation-item-wrapper">
                    <button
                      className={`conversation-item ${currentConversationId === conversation.id ? 'active' : ''}`}
                      onClick={() => onSelectConversation(conversation.id)}
                      title={conversation.title}
                    >
                      <span className="conversation-item-text">
                        {conversation.title}
                      </span>
                    </button>
                    <button
                      className="conversation-delete-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteConversation(conversation.id);
                      }}
                      title="Delete conversation"
                    >
                      🗑️
                    </button>
                  </div>
                ))}
              </div>
            ))
          )}
        </div>
      </div>

      <div className="sidebar-footer">
        <div className="user-avatar">G</div>
        <div className="user-info">
          <h3 className="user-name">guist</h3>
          <p className="user-plan">Free Plan</p>
        </div>
      </div>
    </aside>
  );
};

function groupConversationsByDate(conversations) {
  const groups = {
    'TODAY': [],
    'YESTERDAY': [],
    'THIS WEEK': [],
    'OLDER': []
  };

  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);

  conversations.forEach(item => {
    const itemDate = new Date(item.createdAt);
    const itemDateOnly = new Date(itemDate.getFullYear(), itemDate.getMonth(), itemDate.getDate());

    if (itemDateOnly.getTime() === today.getTime()) {
      groups['TODAY'].push(item);
    } else if (itemDateOnly.getTime() === yesterday.getTime()) {
      groups['YESTERDAY'].push(item);
    } else if (now.getTime() - itemDate.getTime() < 7 * 24 * 60 * 60 * 1000) {
      groups['THIS WEEK'].push(item);
    } else {
      groups['OLDER'].push(item);
    }
  });

  return Object.fromEntries(
    Object.entries(groups).filter(([_, items]) => items.length > 0)
  );
}

export default HistorySidebar;
