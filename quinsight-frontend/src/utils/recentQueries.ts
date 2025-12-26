import { QueryResponse } from "../services/api";
import { LogEntry } from "../components/SessionTracing";
import { ExecutionStep } from "../components/ExecutionStepper";

export interface RecentQuery {
  id: string; // timestamp-based ID: `recent-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`
  questionText: string;
  queryResult: QueryResponse;
  sessionLogs: LogEntry[];
  steps: ExecutionStep[];
  timestamp: number; // Date.now()
}

const STORAGE_KEY = 'quinsight-recent-queries';
const MAX_RECENT_QUERIES = 10;

/**
 * Save a recent query to sessionStorage
 * Enforces sliding window of MAX_RECENT_QUERIES (10)
 */
export function saveRecentQuery(
  questionText: string,
  queryResult: QueryResponse,
  sessionLogs: LogEntry[],
  steps: ExecutionStep[]
): void {
  try {
    // Get existing queries
    const existing = getRecentQueries();
    
    // Create new query entry
    const newQuery: RecentQuery = {
      id: `recent-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`,
      questionText,
      queryResult,
      sessionLogs: sessionLogs.map(log => ({
        ...log,
        timestamp: log.timestamp instanceof Date ? log.timestamp : new Date(log.timestamp)
      })),
      steps,
      timestamp: Date.now()
    };
    
    // Add new query to the beginning (most recent first)
    const updated = [newQuery, ...existing];
    
    // Enforce sliding window - keep only last MAX_RECENT_QUERIES
    const trimmed = updated.slice(0, MAX_RECENT_QUERIES);
    
    // Save to sessionStorage
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed));
    
    console.log(`Saved recent query. Total recent queries: ${trimmed.length}`);
  } catch (error) {
    console.error('Error saving recent query to sessionStorage:', error);
  }
}

/**
 * Get all recent queries from sessionStorage
 */
export function getRecentQueries(): RecentQuery[] {
  try {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    if (!stored) {
      return [];
    }
    
    const parsed = JSON.parse(stored);
    
    // Convert timestamp strings back to Date objects for LogEntry
    return parsed.map((query: RecentQuery) => ({
      ...query,
      sessionLogs: query.sessionLogs.map(log => ({
        ...log,
        timestamp: log.timestamp instanceof Date 
          ? log.timestamp 
          : new Date(log.timestamp)
      }))
    }));
  } catch (error) {
    console.error('Error reading recent queries from sessionStorage:', error);
    return [];
  }
}

/**
 * Clear all recent queries from sessionStorage
 */
export function clearRecentQueries(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
    console.log('Cleared all recent queries from sessionStorage');
  } catch (error) {
    console.error('Error clearing recent queries from sessionStorage:', error);
  }
}
