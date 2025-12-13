import { useState, useCallback } from 'react';
import { queryApi } from '../services/api';

/**
 * Custom hook for managing multiple conversations with chat threads
 */
export const useQuery = () => {
  // conversations = { id: { title, messages: [...], createdAt }, ... }
  const [conversations, setConversations] = useState({});
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Create a new conversation
  const createNewConversation = useCallback(() => {
    const conversationId = `conv-${Date.now()}`;
    const newConversation = {
      id: conversationId,
      title: 'New Conversation',
      messages: [],
      createdAt: new Date(),
    };
    
    setConversations((prev) => ({
      ...prev,
      [conversationId]: newConversation,
    }));
    
    setCurrentConversationId(conversationId);
    setError(null);
    
    return conversationId;
  }, []);

  // Switch to a conversation
  const switchConversation = useCallback((conversationId) => {
    setConversations((prev) => {
      if (prev[conversationId]) {
        setCurrentConversationId(conversationId);
        setError(null);
        return prev;
      }
      return prev;
    });
  }, []);

  // Delete a conversation
  const deleteConversation = useCallback((conversationId) => {
    setConversations((prev) => {
      const updated = { ...prev };
      delete updated[conversationId];
      
      // If deleted conversation was active, switch to another or create new
      if (currentConversationId === conversationId) {
        const remaining = Object.keys(updated);
        if (remaining.length > 0) {
          setCurrentConversationId(remaining[0]);
        } else {
          // Will create new conversation
          setCurrentConversationId(null);
        }
      }
      
      return updated;
    });
  }, [currentConversationId]);

  // Get current conversation messages - compute directly
  const currentMessages = currentConversationId && conversations[currentConversationId]
    ? conversations[currentConversationId].messages || []
    : [];

  // Submit query to current conversation
  const submit = useCallback(async (question, mode = 'realtime', top_k = 3) => {
    if (!question.trim()) {
      setError('Please enter a question');
      return;
    }

    setLoading(true);
    setError(null);

    // Generate unique message ID at submission time
    const messageId = `msg-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

    try {
      console.log(`[useQuery] Submitting query: "${question.substring(0, 50)}..."`);
      const data = await queryApi.submitQuery(question, mode, top_k);
      console.log(`[useQuery] Received response with ID: ${messageId}`);
      
      // Create message pair
      const userMessage = {
        id: `${messageId}-user`,
        type: 'user',
        content: question,
        timestamp: new Date(),
      };
      
      const aiMessage = {
        id: `${messageId}-ai`,
        type: 'ai',
        content: data.answer,
        sources: data.sources || [],
        response_time_ms: data.response_time_ms,
        cache_hit: data.cache_hit || false,
        mode: data.mode,
        followups: data.followups || [],
        timestamp: new Date(),
      };
      
      // Add both messages to appropriate conversation
      setConversations((prev) => {
        const updated = { ...prev };
        let targetConvId = currentConversationId;
        let newConvCreated = false;
        
        // If no current conversation, we need to find or create one
        if (!targetConvId) {
          // Get first available conversation
          const convIds = Object.keys(prev);
          if (convIds.length > 0) {
            targetConvId = convIds[0];
          } else {
            // Create new conversation
            targetConvId = `conv-${Date.now()}`;
            newConvCreated = true;
            updated[targetConvId] = {
              id: targetConvId,
              title: 'New Conversation',
              messages: [],
              createdAt: new Date(),
            };
          }
        }
        
        const conversation = updated[targetConvId];
        
        if (conversation) {
          // Check if messages already exist (deduplication)
          const messageIds = new Set(conversation.messages.map(m => m.id));
          const isDuplicate = messageIds.has(userMessage.id) || messageIds.has(aiMessage.id);
          
          if (!isDuplicate) {
            // Create a new array with added messages
            const newMessages = [
              ...conversation.messages,
              userMessage,
              aiMessage
            ];
            conversation.messages = newMessages;
            console.log(`[useQuery] Added messages to conversation. Total messages: ${newMessages.length}`);
            
            // Update title if still default
            if (!conversation.title || conversation.title === 'New Conversation') {
              conversation.title = question.substring(0, 50) + (question.length > 50 ? '...' : '');
            }
          } else {
            console.warn('[useQuery] Duplicate message detected, skipping');
          }
        }
        
        // Set current conversation ID if needed
        if (newConvCreated && !currentConversationId) {
          setCurrentConversationId(targetConvId);
        }
        
        return updated;
      });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        'Failed to get answer. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  }, [currentConversationId]);

  // Clear all conversations
  const reset = useCallback(() => {
    setConversations({});
    setCurrentConversationId(null);
    setError(null);
    setLoading(false);
  }, []);

  return {
    conversations,
    currentConversationId,
    currentMessages,
    loading,
    error,
    submit,
    reset,
    createNewConversation,
    switchConversation,
    deleteConversation,
  };
};

export default useQuery;
