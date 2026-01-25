import { useState, useEffect } from 'react';

/**
 * Custom hook for persisting state in sessionStorage
 * Automatically saves state to sessionStorage and restores it on mount
 * Handles Date objects by converting them back from ISO strings
 * 
 * @param key - The sessionStorage key to use
 * @param initialValue - The initial value if nothing is stored
 * @returns A tuple of [state, setState] similar to useState
 */
export function usePersistedSessionState<T>(
  key: string,
  initialValue: T
): [T, React.Dispatch<React.SetStateAction<T>>] {
  const [state, setState] = useState<T>(() => {
    try {
      const item = sessionStorage.getItem(key);
      if (!item) {
        return initialValue;
      }
      
      // Parse with reviver to restore Date objects
      const parsed = JSON.parse(item, (key, value) => {
        // Check if this is a timestamp field and the value looks like a date string
        if (key === 'timestamp' && typeof value === 'string') {
          const date = new Date(value);
          // Only convert if it's a valid date
          if (!isNaN(date.getTime())) {
            return date;
          }
        }
        return value;
      });
      
      // For conversation messages array, ensure all timestamps are Date objects
      if (key === 'quinsight-conversation' && Array.isArray(parsed)) {
        return parsed.map((msg: any) => {
          if (msg && msg.timestamp) {
            if (typeof msg.timestamp === 'string') {
              return {
                ...msg,
                timestamp: new Date(msg.timestamp)
              };
            }
          }
          return msg;
        }) as T;
      }
      
      // Add handling for session logs (both dashboard and conversation)
      if ((key === 'quinsight-dashboard-session-logs' || key === 'quinsight-conversation-session-logs') && Array.isArray(parsed)) {
        return parsed.map((log: any) => {
          if (log && log.timestamp) {
            if (typeof log.timestamp === 'string') {
              return {
                ...log,
                timestamp: new Date(log.timestamp)
              };
            }
          }
          return log;
        }) as T;
      }
      
      return parsed;
    } catch (error) {
      console.error(`Error loading ${key} from sessionStorage:`, error);
      return initialValue;
    }
  });

  useEffect(() => {
    try {
      if (state !== null && state !== undefined) {
        sessionStorage.setItem(key, JSON.stringify(state));
      } else {
        sessionStorage.removeItem(key);
      }
    } catch (error) {
      if (error instanceof DOMException && error.name === 'QuotaExceededError') {
        console.error(`Storage quota exceeded for ${key}. Data not persisted.`);
        // Optionally: Show user notification or trim old messages
      } else {
        console.error(`Error saving ${key} to sessionStorage:`, error);
      }
    }
  }, [key, state]);

  return [state, setState] as const;
}

