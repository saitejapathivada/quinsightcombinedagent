/**
 * Application Configuration
 * 
 * Configurable values that can be set via environment variables.
 * These values allow client-specific configuration without code changes.
 */

export const APP_CONFIG = {
  // Recent queries - sliding window limit
  MAX_RECENT_QUERIES: parseInt(import.meta.env.VITE_MAX_RECENT_QUERIES || '10', 10),
  
  // API settings
  API_TIMEOUT: parseInt(import.meta.env.VITE_API_TIMEOUT || '120000', 10), // 120 seconds default
  MAX_RETRIES: parseInt(import.meta.env.VITE_MAX_RETRIES || '1', 10),
  RETRY_DELAY: parseInt(import.meta.env.VITE_RETRY_DELAY || '2000', 10), // 2 seconds default
};

// Log configuration on load (for debugging)
console.log('App Configuration:', {
  MAX_RECENT_QUERIES: APP_CONFIG.MAX_RECENT_QUERIES,
  API_TIMEOUT: APP_CONFIG.API_TIMEOUT,
  MAX_RETRIES: APP_CONFIG.MAX_RETRIES,
  RETRY_DELAY: APP_CONFIG.RETRY_DELAY,
  env: {
    VITE_MAX_RECENT_QUERIES: import.meta.env.VITE_MAX_RECENT_QUERIES,
    VITE_API_TIMEOUT: import.meta.env.VITE_API_TIMEOUT,
    VITE_MAX_RETRIES: import.meta.env.VITE_MAX_RETRIES,
    VITE_RETRY_DELAY: import.meta.env.VITE_RETRY_DELAY,
  }
});

