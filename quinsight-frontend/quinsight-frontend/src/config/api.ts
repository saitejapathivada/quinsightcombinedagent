/**
 * API Configuration
 * 
 * Configure API endpoints and settings here.
 * Update these values when backend is ready.
 */

export const API_CONFIG = {
  // Base URL for API - set via environment variable
  BASE_URL: import.meta.env.VITE_API_BASE_URL || 'https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod',
  
  // API endpoints
  ENDPOINTS: {
    QUERY_EXECUTE: '/query/execute',
    QUERY_PIPELINE: '/query/pipeline',
    SESSION_CREATE: '/session/create',
    SESSION_METRICS: '/session/metrics',
    QUERIES_SAVE: '/queries/save',
    QUERIES_SAVED: '/queries/saved',
    HEALTH: '/health',
  },
  
  // Request settings
  TIMEOUT: 30000, // 30 seconds
  RETRY_ATTEMPTS: 3,
  RETRY_DELAY: 1000, // 1 second
};

/**
 * Get full API URL for an endpoint
 */
export function getApiUrl(endpoint: string): string {
  return `${API_CONFIG.BASE_URL}${endpoint}`;
}

/**
 * Check if API is configured
 */
export function isApiConfigured(): boolean {
  return !!import.meta.env.VITE_API_BASE_URL;
}

