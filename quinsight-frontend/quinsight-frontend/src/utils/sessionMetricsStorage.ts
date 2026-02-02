/**
 * Utility functions for persisting session metrics in sessionStorage
 */

import { SessionMetrics } from '../services/api';

const STORAGE_KEY = 'quinsight-session-metrics';

/**
 * Save session metrics to sessionStorage
 */
export function saveSessionMetrics(metrics: SessionMetrics): void {
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(metrics));
    console.log('Saved session metrics to sessionStorage:', metrics);
  } catch (error) {
    console.error('Error saving session metrics to sessionStorage:', error);
  }
}

/**
 * Get session metrics from sessionStorage
 */
export function getSessionMetrics(): SessionMetrics | null {
  try {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    if (!stored) {
      return null;
    }
    
    const parsed = JSON.parse(stored) as SessionMetrics;
    console.log('Loaded session metrics from sessionStorage:', parsed);
    return parsed;
  } catch (error) {
    console.error('Error reading session metrics from sessionStorage:', error);
    return null;
  }
}

/**
 * Clear session metrics from sessionStorage
 */
export function clearSessionMetrics(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
    console.log('Cleared session metrics from sessionStorage');
  } catch (error) {
    console.error('Error clearing session metrics from sessionStorage:', error);
  }
}

