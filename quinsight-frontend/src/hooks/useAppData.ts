/**
 * Custom hook for fetching application data
 * Only fetches data after user is authenticated
 */

import { useEffect, useState } from 'react';
import {
  getFaqQueries,
  getRecentQueries,
  getInfrastructureSpend,
  getSystemMetrics,
  getSavedQueries,
  getSessionMetrics,
  type FaqQuestion,
  type SessionMetrics,
  type InfrastructureSpend,
  type SystemMetrics,
  type SavedQuery,
} from '../services/api';

interface UseAppDataProps {
  isAuthenticated: boolean;
  isCheckingAuth: boolean;
  sessionId: string | null;
  activeRole?: string; // The selected role name (e.g., "Credit", "Personal Loans")
}

interface UseAppDataReturn {
  faqQueries: FaqQuestion[];
  recentQueries: string[];
  savedQueries: SavedQuery[];
  infrastructureSpend: InfrastructureSpend | null;
  systemMetrics: SystemMetrics | null;
  sessionMetrics: SessionMetrics | null;
  isLoading: boolean;
  error: string | null;
}

/**
 * Custom hook to manage all application data fetching
 * Only fetches data when user is authenticated
 */
export function useAppData({
  isAuthenticated,
  isCheckingAuth,
  sessionId,
  activeRole,
}: UseAppDataProps): UseAppDataReturn {
  const [faqQueries, setFaqQueries] = useState<FaqQuestion[]>([]);
  const [recentQueries, setRecentQueries] = useState<string[]>([]);
  const [savedQueries, setSavedQueries] = useState<SavedQuery[]>([]);
  const [infrastructureSpend, setInfrastructureSpend] = useState<InfrastructureSpend | null>(null);
  const [systemMetrics, setSystemMetrics] = useState<SystemMetrics | null>(null);
  const [sessionMetrics, setSessionMetrics] = useState<SessionMetrics | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * Sort FAQ queries by ID (extract numeric part from IDs like "faq_003")
   */
  const sortFaqQueries = (faqs: FaqQuestion[]): FaqQuestion[] => {
    return [...faqs].sort((a, b) => {
      // Extract numeric part from IDs like "faq_003" or just "003"
      const extractNumber = (id: string): number => {
        // Match pattern like "faq_003" or "_003" or just "003"
        const match = id.match(/_?(\d+)$/);
        if (match && match[1]) {
          return parseInt(match[1], 10);
        }
        // Fallback: try to parse the whole ID as number
        const num = parseInt(id, 10);
        return isNaN(num) ? 0 : num;
      };

      const idA = extractNumber(a.id);
      const idB = extractNumber(b.id);

      // If both IDs have numeric parts, sort numerically
      if (idA !== 0 && idB !== 0) {
        return idA - idB;
      }
      // Otherwise, sort alphabetically
      return a.id.localeCompare(b.id);
    });
  };

  /**
   * Fetch initial application data (FAQ queries, recent queries, etc.)
   * Only runs when user is authenticated AND has selected a role
   */
  useEffect(() => {
    // Don't fetch if still checking auth, not authenticated, or no role selected
    if (isCheckingAuth || !isAuthenticated || !activeRole) {
      return;
    }

    const fetchInitialData = async () => {
      setIsLoading(true);
      setError(null);

      try {
        console.log('Fetching initial application data with role:', activeRole);

        // Fetch FAQ queries with active role filter
        console.log('Fetching FAQ queries with active role:', activeRole);
        const faq = await getFaqQueries(activeRole);
        console.log('FAQ queries received:', faq);
        const sortedFaq = sortFaqQueries(faq);
        console.log('FAQ queries sorted by ID:', sortedFaq);
        setFaqQueries(sortedFaq);

        // Fetch recent queries
        const recent = await getRecentQueries();
        setRecentQueries(recent);

        // Fetch infrastructure spend
        const spend = await getInfrastructureSpend();
        setInfrastructureSpend(spend);

        // Fetch system metrics
        const metrics = await getSystemMetrics();
        setSystemMetrics(metrics);

        // Fetch saved queries
        const saved = await getSavedQueries();
        if (saved.length > 0) {
          setSavedQueries(saved);
        }

        console.log('Initial application data fetched successfully');
      } catch (error) {
        console.error('Error fetching initial data:', error);
        setError(error instanceof Error ? error.message : 'Failed to fetch application data');
        // Continue with empty data - app will show empty states
      } finally {
        setIsLoading(false);
      }
    };

    fetchInitialData();
  }, [isAuthenticated, isCheckingAuth, activeRole]);

  /**
   * Fetch session metrics when sessionId changes
   * Only runs when user is authenticated and sessionId is available
   */
  useEffect(() => {
    // Don't fetch if still checking auth, not authenticated, or no sessionId
    if (isCheckingAuth || !isAuthenticated || !sessionId) {
      return;
    }

    const fetchSessionMetrics = async () => {
      try {
        console.log('Fetching session metrics for sessionId:', sessionId);
        const metrics = await getSessionMetrics(sessionId);
        setSessionMetrics(metrics);
        console.log('Session metrics fetched successfully');
      } catch (error) {
        console.error('Error fetching session metrics:', error);
        // Continue without session metrics - this is not critical
        // CORS errors are expected for this endpoint, so we don't set error state
      }
    };

    fetchSessionMetrics();
  }, [sessionId, isAuthenticated, isCheckingAuth]);

  return {
    faqQueries,
    recentQueries,
    savedQueries,
    infrastructureSpend,
    systemMetrics,
    sessionMetrics,
    isLoading,
    error,
  };
}

