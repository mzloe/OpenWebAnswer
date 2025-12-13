import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  timeout: 180000, // 2 minutes - increased from 30s for long-running QA queries
});

export const queryApi = {
  /**
   * Submit a question to the QA API
   */
  submitQuery: async (question, mode = 'realtime', top_k = 3) => {
    const response = await api.post('/api/query', {
      question,
      mode,
      top_k,
      stream: false,
    });
    return response.data;
  },

  /**
   * Get health status of the API
   */
  health: async () => {
    const response = await api.get('/api/health');
    return response.data;
  },

  /**
   * Get query history
   */
  getHistory: async (page = 1, limit = 20) => {
    const response = await api.get('/api/history', {
      params: { page, limit },
    });
    return response.data;
  },

  /**
   * Get cache status
   */
  getCacheStatus: async () => {
    try {
      const response = await api.get('/api/cache/status');
      return response.data;
    } catch (error) {
      // Cache endpoint may not be implemented yet
      return null;
    }
  },
};

export default api;
