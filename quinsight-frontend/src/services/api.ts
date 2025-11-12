/**
 * API Service Layer
 * 
 * This file contains all API calls to the backend.
 * Backend team should implement these endpoints and update the base URL in .env
 */

// API Configuration
// For AWS API Gateway, set VITE_API_BASE_URL to your API Gateway base URL
// FAQ List API: https://phyrckuwi1.execute-api.us-west-2.amazonaws.com/dev
// FAQ Execution API: https://dzjuknl5v9.execute-api.us-west-2.amazonaws.com/dev
// For local development, set to: http://localhost:8000/api
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
// Separate base URL for FAQ execution if different API Gateway
// Default to the FAQ execution API Gateway URL
// FAQ Execution API Gateway - update this if your API Gateway ID is different
// Current: 486shrrn02 (from your logs)
// Previous: dzjuknl5v9
const FAQ_EXECUTION_BASE_URL = import.meta.env.VITE_FAQ_EXECUTION_BASE_URL || 
  import.meta.env.VITE_API_BASE_URL || 
  'https://486shrrn02.execute-api.us-west-2.amazonaws.com/dev';

// Log configuration on load
console.log('API Configuration:', {
  API_BASE_URL,
  FAQ_EXECUTION_BASE_URL,
  env: {
    VITE_API_BASE_URL: import.meta.env.VITE_API_BASE_URL,
    VITE_FAQ_EXECUTION_BASE_URL: import.meta.env.VITE_FAQ_EXECUTION_BASE_URL,
  }
});
const API_TIMEOUT = 30000; // 30 seconds

// Types for API requests and responses
export interface QueryRequest {
  query: string;
  sessionId?: string;
}

export interface QueryResponse {
  success: boolean;
  data: {
    sqlQuery: string;
    tableData: any[];
    summary: any;
    visualization?: {
      status: string;
      kpis?: Array<{
        label: string;
        value: string;
        icon: string;
        trend: string | null;
      }>;
      data?: {
        columns: string[];
        rows: any[];
      };
      visualization?: {
        type: string;
        title: string;
        chart_data: {
          labels: string[];
          datasets: Array<{
            label: string;
            data: number[];
            borderColor?: string;
            backgroundColor?: string;
            fill?: boolean;
            tension?: number;
            pointRadius?: number;
            pointHoverRadius?: number;
            pointBackgroundColor?: string;
            pointBorderColor?: string;
            pointBorderWidth?: number;
          }>;
        };
        config?: any;
        alternative_views?: Array<{
          type: string;
          description: string;
        }>;
      };
      insights?: {
        key_findings?: string[];
        recommendations?: Array<{
          category: string;
          text: string;
          color: string;
        }>;
      };
      metadata?: {
        row_count?: number;
        column_count?: number;
        columns?: string[];
        chart_reasoning?: string;
        question_id?: string;
        source?: string;
      };
    };
    insights?: string[];
  };
  metadata?: {
    executionTime: number;
    tokensUsed?: number;
    cost?: number;
  };
  error?: string;
}

export interface ExecutionStepStatus {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'completed' | 'error';
  message?: string;
}

export interface PipelineResponse {
  steps: ExecutionStepStatus[];
  query: string;
  sessionId: string;
}

export interface SessionMetrics {
  questionsAsked: number;
  inputTokens: number;
  outputTokens: number;
  cost: {
    bedrock: number;
    llm: number;
    redshift: number;
    infrastructure: number;
    total: number;
  };
}

export interface SystemHealthResponse {
  status: 'healthy' | 'degraded' | 'down';
  services: {
    bedrock: boolean;
    redshift: boolean;
    llm: boolean;
  };
  message?: string;
}

/**
 * Execute a natural language query
 * POST /api/query/execute
 */
export async function executeQuery(request: QueryRequest): Promise<QueryResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/query/execute`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.message || `HTTP error! status: ${response.status}`);
    }

    const data: QueryResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error executing query:', error);
    throw error;
  }
}

/**
 * Get pipeline execution status
 * GET /api/query/pipeline/:sessionId
 */
export async function getPipelineStatus(sessionId: string): Promise<PipelineResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/query/pipeline/${sessionId}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data: PipelineResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error getting pipeline status:', error);
    throw error;
  }
}

/**
 * Get session metrics
 * GET /api/session/metrics/:sessionId
 */
export async function getSessionMetrics(sessionId: string): Promise<SessionMetrics> {
  try {
    const response = await fetch(`${API_BASE_URL}/session/metrics/${sessionId}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data: SessionMetrics = await response.json();
    return data;
  } catch (error) {
    console.error('Error getting session metrics:', error);
    throw error;
  }
}

/**
 * Get system health status
 * GET /api/health
 */
export async function getSystemHealth(): Promise<SystemHealthResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(5000), // Shorter timeout for health checks
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data: SystemHealthResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error getting system health:', error);
    // Return degraded status if health check fails
    return {
      status: 'down',
      services: {
        bedrock: false,
        redshift: false,
        llm: false,
      },
      message: 'Unable to connect to backend services',
    };
  }
}

/**
 * Save a query
 * POST /api/queries/save
 */
export async function saveQuery(query: string): Promise<{ success: boolean; id?: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/queries/save`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ query }),
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Error saving query:', error);
    throw error;
  }
}

/**
 * Get saved queries
 * GET /api/queries/saved
 */
export async function getSavedQueries(): Promise<string[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/queries/saved`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data.queries || [];
  } catch (error) {
    console.error('Error getting saved queries:', error);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Create a new session
 * POST /api/session/create
 */
export async function createSession(): Promise<{ sessionId: string }> {
  // Skip session creation if API is not configured - it's optional for FAQ queries
  if (!API_BASE_URL || API_BASE_URL.includes('localhost')) {
    console.warn('Skipping session creation - API not configured');
    return { sessionId: 'temp-session-' + Date.now() };
  }
  
  const url = `${API_BASE_URL}/session/create`;
  console.log('Creating session:', url);
  
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    // Session creation is optional - don't throw, just return a temp session ID
    console.warn('Session creation failed (continuing with temp session):', error);
    return { sessionId: 'temp-session-' + Date.now() };
  }
}

/**
 * FAQ Question interface
 */
export interface FaqQuestion {
  id: string;
  question: string;
}

/**
 * FAQ API Response (raw format from backend)
 */
interface FaqApiResponse {
  query: string;
  result: any[];
  visualization?: {
    status: string;
    kpis?: Array<{
      label: string;
      value: string;
      icon: string;
      trend: string | null;
    }>;
    data?: {
      columns: string[];
      rows: any[];
    };
    visualization?: {
      type: string;
      title: string;
      chart_data: {
        labels: string[];
        datasets: Array<{
          label: string;
          data: number[];
          borderColor?: string;
          backgroundColor?: string;
          fill?: boolean;
          tension?: number;
          pointRadius?: number;
          pointHoverRadius?: number;
          pointBackgroundColor?: string;
          pointBorderColor?: string;
          pointBorderWidth?: number;
        }>;
      };
      config?: any;
      alternative_views?: Array<{
        type: string;
        description: string;
      }>;
    };
    insights?: {
      key_findings?: string[];
      recommendations?: Array<{
        category: string;
        text: string;
        color: string;
      }>;
    };
    metadata?: {
      row_count?: number;
      column_count?: number;
      columns?: string[];
      chart_reasoning?: string;
      question_id?: string;
      source?: string;
    };
  };
}

/**
 * Get FAQ queries
 * GET /api/queries/faq
 * 
 * Returns list of FAQ questions with IDs from DynamoDB
 */
export async function getFaqQueries(): Promise<FaqQuestion[]> {
  const url = `${API_BASE_URL}/api/queries/faq`;
  console.log('Fetching FAQ queries from:', url);
  
  try {
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('FAQ API error response:', response.status, errorText);
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    console.log('FAQ API response:', data);
    
    // Backend should return: { queries: [{ id: "1", question: "..." }, ...] }
    const queries = data.queries || [];
    console.log('Parsed FAQ queries:', queries);
    return queries;
  } catch (error) {
    console.error('Error getting FAQ queries:', error);
    console.error('API_BASE_URL:', API_BASE_URL);
    console.error('Full URL attempted:', url);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Execute FAQ query by ID
 * GET /faq/:questionId
 * 
 * This endpoint returns SQL query and results from Redshift
 * 
 * URL format: https://dzjuknl5v9.execute-api.us-west-2.amazonaws.com/dev/faq/<questionId>
 * Example: https://dzjuknl5v9.execute-api.us-west-2.amazonaws.com/dev/faq/2
 * 
 * The questionId is dynamically appended based on which FAQ question the user clicks
 */
export async function executeFaqById(questionId: string): Promise<QueryResponse> {
  // Construct URL dynamically: base URL + /faq/ + question ID
  // Example: https://dzjuknl5v9.execute-api.us-west-2.amazonaws.com/dev/faq/2
  const url = `${FAQ_EXECUTION_BASE_URL}/faq/${questionId}`;
  console.log('Executing FAQ query:', questionId);
  console.log('FAQ Execution URL:', url);
  console.log('FAQ_EXECUTION_BASE_URL:', FAQ_EXECUTION_BASE_URL);
  
  try {
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => '');
      console.error('FAQ API error response:', response.status, errorText);
      throw new Error(`HTTP error! status: ${response.status} - ${errorText}`);
    }

    const apiData: FaqApiResponse = await response.json();
    console.log('FAQ API response received:', apiData);
    
    // Transform API response to QueryResponse format
    const queryResponse: QueryResponse = {
      success: true,
      data: {
        sqlQuery: apiData.query || '',
        tableData: apiData.result || [],
        summary: {},
        // Include visualization data if available
        visualization: apiData.visualization ? {
          status: apiData.visualization.status || 'complete',
          kpis: apiData.visualization.kpis,
          data: apiData.visualization.data,
          visualization: apiData.visualization.visualization,
          insights: apiData.visualization.insights,
          metadata: apiData.visualization.metadata,
        } : undefined,
        // Extract key findings as insights array for backward compatibility
        insights: apiData.visualization?.insights?.key_findings || [],
      },
      metadata: {
        executionTime: 0,
        tokensUsed: 0,
        cost: 0,
      },
    };

    return queryResponse;
  } catch (error) {
    console.error('Error executing FAQ query:', error);
    console.error('Full error details:', {
      message: error instanceof Error ? error.message : String(error),
      url: url,
      baseUrl: FAQ_EXECUTION_BASE_URL,
    });
    throw error;
  }
}

/**
 * Get recent queries
 * GET /api/queries/recent
 */
export async function getRecentQueries(): Promise<string[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/queries/recent`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data.queries || [];
  } catch (error) {
    console.error('Error getting recent queries:', error);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Get infrastructure spend data
 * GET /api/infrastructure/spend
 */
export interface InfrastructureSpend {
  last30Days: {
    total: number;
    dailyAvg: number;
    changePercent: number;
    breakdown: {
      compute: number;
      storage: number;
      network: number;
    };
  };
  sinceInception: {
    total: number;
    avgPerQuery: number;
    memberSince: string;
    totalQueries: number;
    mostExpensiveQuery?: {
      query: string;
      cost: number;
    };
  };
}

export async function getInfrastructureSpend(): Promise<InfrastructureSpend | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/infrastructure/spend`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Error getting infrastructure spend:', error);
    // Return null on error to allow app to continue
    return null;
  }
}

/**
 * Get system metrics
 * GET /api/system/metrics
 */
export interface SystemMetrics {
  system: Array<{
    id: string;
    label: string;
    value: string;
    status: 'healthy' | 'degraded' | 'down';
    description: string;
  }>;
  database: Array<{
    id: string;
    label: string;
    value: string;
    status: 'healthy' | 'degraded' | 'down';
    description: string;
  }>;
}

export async function getSystemMetrics(): Promise<SystemMetrics | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/system/metrics`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      signal: AbortSignal.timeout(API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Error getting system metrics:', error);
    // Return null on error to allow app to continue
    return null;
  }
}

