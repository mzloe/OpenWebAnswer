import { useState } from 'react';
import { queryApi } from '../services/api';

/**
 * Custom hook for submitting queries to the QA API
 */
export const useQuery = () => {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const submit = async (question, mode = 'realtime', top_k = 3) => {
    if (!question.trim()) {
      setError('Please enter a question');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await queryApi.submitQuery(question, mode, top_k);
      setResult(data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        'Failed to get answer. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setResult(null);
    setError(null);
    setLoading(false);
  };

  return {
    result,
    loading,
    error,
    submit,
    reset,
  };
};

export default useQuery;
