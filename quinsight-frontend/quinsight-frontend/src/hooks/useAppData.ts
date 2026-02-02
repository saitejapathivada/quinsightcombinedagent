/**
 * Custom hook for fetching application data
 * Only fetches data after user is authenticated
 */

import { useEffect, useState } from 'react';
import {
  getFaqQueries,
  getInfrastructureSpend,
  getSystemMetrics,
  getSavedQueries,
  getRecentQueries,
  type FaqQuestion,
  type InfrastructureSpend,
  type SystemMetrics,
  type SavedQuery,
  type RecentQuery,
} from '../services/api';

interface UseAppDataProps {
  isAuthenticated: boolean;
  isCheckingAuth: boolean;
  activeRole?: string; // The selected role name (e.g., "Credit", "Personal Loans")
}

interface UseAppDataReturn {
  faqQueries: FaqQuestion[];
  savedQueries: SavedQuery[];
  recentQueries: RecentQuery[];
  infrastructureSpend: InfrastructureSpend | null;
  systemMetrics: SystemMetrics | null;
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
  activeRole,
}: UseAppDataProps): UseAppDataReturn {
  const [faqQueries, setFaqQueries] = useState<FaqQuestion[]>([]);
  const [savedQueries, setSavedQueries] = useState<SavedQuery[]>([]);
  const [recentQueries, setRecentQueries] = useState<RecentQuery[]>([]);
  const [infrastructureSpend, setInfrastructureSpend] = useState<InfrastructureSpend | null>(null);
  const [systemMetrics, setSystemMetrics] = useState<SystemMetrics | null>(null);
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

        // Fetch recent queries from backend
        const recent = await getRecentQueries();
        if (recent.length > 0) {
          setRecentQueries(recent);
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

  return {
    faqQueries,
    savedQueries,
    recentQueries,
    infrastructureSpend,
    systemMetrics,
    isLoading,
    error,
  };
}

