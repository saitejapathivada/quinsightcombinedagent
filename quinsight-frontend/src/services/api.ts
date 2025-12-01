/**
 * API Service Layer
 * 
 * This file contains all API calls to the backend.
 * Backend team should implement these endpoints and update the base URL in .env
 */

import { SignatureV4 } from '@aws-sdk/signature-v4';
import { HttpRequest } from '@aws-sdk/protocol-http';
import { Sha256 } from '@aws-crypto/sha256-js';

// API Configuration
// API Base URL for FAQ Questions endpoint
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 
  'https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod';
  
// Bedrock AgentCore Runtime endpoint (direct)
const BEDROCK_AGENTCORE_ENDPOINT = import.meta.env.VITE_BEDROCK_AGENTCORE_ENDPOINT || 
  'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT';

// Proxy endpoint (simple solution - handles SigV4 signing on server)
// Set VITE_USE_PROXY=true to use the proxy instead of direct signing
const USE_PROXY = import.meta.env.VITE_USE_PROXY === 'true' || import.meta.env.VITE_USE_PROXY === '1';
const PROXY_URL = import.meta.env.VITE_PROXY_URL || 'http://localhost:3001';
const PROXY_ENDPOINT = `${PROXY_URL}/api/bedrock/invoke`;

// Log configuration on load
console.log('API Configuration:', {
  API_BASE_URL,
  BEDROCK_AGENTCORE_ENDPOINT,
  USE_PROXY,
  PROXY_URL: USE_PROXY ? PROXY_ENDPOINT : 'N/A',
  env: {
    VITE_API_BASE_URL: import.meta.env.VITE_API_BASE_URL,
    VITE_BEDROCK_AGENTCORE_ENDPOINT: import.meta.env.VITE_BEDROCK_AGENTCORE_ENDPOINT,
    VITE_USE_PROXY: import.meta.env.VITE_USE_PROXY,
    VITE_PROXY_URL: import.meta.env.VITE_PROXY_URL,
    hasAccessKey: !!import.meta.env.VITE_AWS_ACCESS_KEY_ID,
    hasSecretKey: !!import.meta.env.VITE_AWS_SECRET_ACCESS_KEY,
    hasSessionToken: !!import.meta.env.VITE_AWS_SESSION_TOKEN,
  }
});
const API_TIMEOUT = 120000; // 120 seconds - Bedrock queries can take longer

// Generate unique session ID (33+ characters as required by Bedrock AgentCore)
function generateSessionId(): string {
  // Generate a UUID-like string with timestamp to ensure uniqueness and 33+ characters
  const timestamp = Date.now().toString(36);
  const random = Math.random().toString(36).substring(2, 15);
  const extra = Math.random().toString(36).substring(2, 15);
  return `session-${timestamp}-${random}-${extra}`.substring(0, 40); // Ensure at least 33 chars
}

// AWS Credentials from environment variables (temporary - will be handled differently going forward)
// Note: Vite requires VITE_ prefix for environment variables to be accessible in browser
function getAwsCredentials() {
  const accessKeyId = import.meta.env.VITE_AWS_ACCESS_KEY_ID || import.meta.env.AWS_ACCESS_KEY_ID;
  const secretAccessKey = import.meta.env.VITE_AWS_SECRET_ACCESS_KEY || import.meta.env.AWS_SECRET_ACCESS_KEY;
  const sessionToken = import.meta.env.VITE_AWS_SESSION_TOKEN || import.meta.env.AWS_SESSION_TOKEN;
  
  if (!accessKeyId || !secretAccessKey) {
    console.warn('AWS credentials not found in environment variables. Please set VITE_AWS_ACCESS_KEY_ID and VITE_AWS_SECRET_ACCESS_KEY in .env file');
    console.warn('Available env vars:', {
      hasAccessKey: !!import.meta.env.VITE_AWS_ACCESS_KEY_ID,
      hasSecretKey: !!import.meta.env.VITE_AWS_SECRET_ACCESS_KEY,
      hasSessionToken: !!import.meta.env.VITE_AWS_SESSION_TOKEN,
    });
    return null;
  }
  
  return {
    accessKeyId,
    secretAccessKey,
    sessionToken, // Optional, for temporary credentials
  };
}

// Sign request with AWS SigV4 for Bedrock AgentCore
// Returns signed request details that can be used with fetch()
async function signRequest(url: string, method: string, body: string, headers: Record<string, string>): Promise<{
  url: string;
  method: string;
  headers: Record<string, string>;
  body: string | undefined;
}> {
  const credentials = getAwsCredentials();
  
  if (!credentials) {
    // Bedrock AgentCore requires authentication - throw error if credentials not available
    const error = new Error('AWS credentials not found. Please set VITE_AWS_ACCESS_KEY_ID, VITE_AWS_SECRET_ACCESS_KEY (and optionally VITE_AWS_SESSION_TOKEN) in your .env file.');
    console.error('SigV4 Signing Error:', error.message);
    throw error;
  }
  
  console.log('Signing request with AWS credentials (Access Key ID:', credentials.accessKeyId.substring(0, 8) + '...)');
  
  // Parse URL to extract region
  const urlObj = new URL(url);
  const region = urlObj.hostname.includes('us-west-2') ? 'us-west-2' : 'us-east-1';
  
  // CRITICAL: Preserve original path encoding for signing
  // urlObj.pathname is URL-decoded, but AWS SigV4 requires the original encoded path
  // Extract path+query from original URL string to preserve % encoding (e.g., %3A for :)
  const urlAfterHost = url.substring(url.indexOf(urlObj.hostname) + urlObj.hostname.length);
  const originalPathWithQuery = urlAfterHost.split('#')[0]; // Remove fragment if any
  
  // Create signer with SHA256 crypto implementation
  // Note: Service must be 'bedrock-agentcore' for Bedrock AgentCore API
  const signer = new SignatureV4({
    credentials,
    region,
    service: 'bedrock-agentcore',
    sha256: Sha256,
  });
  
  // Prepare headers for signing
  // AWS SigV4 requires headers to be normalized (lowercase) for canonical request
  // CRITICAL: 'host' header MUST be included in signed headers
  const normalizedHeaders: Record<string, string> = {};
  
  // Add user-provided headers first (normalize to lowercase)
  Object.entries(headers).forEach(([key, value]) => {
    normalizedHeaders[key.toLowerCase()] = String(value);
  });
  
  // Ensure Content-Type is set for POST requests with body
  if (method === 'POST' && body && !normalizedHeaders['content-type']) {
    normalizedHeaders['content-type'] = 'application/json';
  }
  
  // CRITICAL: Add host header - MUST be included in signed headers for AWS SigV4
  // Use lowercase key to match AWS SigV4 canonical request format
  normalizedHeaders['host'] = urlObj.hostname;
  
  // Normalize body to string if provided
  // CRITICAL: Use body exactly as provided (like Python's requests.json=payload)
  // Do NOT re-stringify as it can change key order, null handling, or formatting
  // Python's requests library serializes once and we sign that exact serialization
  let bodyString: string | undefined;
  if (body) {
    // If body is already a string (already JSON.stringify'd), use it as-is
    // Only stringify if it's an object (shouldn't happen in our code, but handle it)
    bodyString = typeof body === 'string' ? body : JSON.stringify(body);
  }
  
  // Create HTTP request for signing
  // Protocol should be 'https' or 'http' (without colon)
  // CRITICAL: Remove trailing colon from protocol
  const protocol = urlObj.protocol.endsWith(':') 
    ? urlObj.protocol.slice(0, -1) 
    : urlObj.protocol;
  
  // Log protocol before creating request
  console.log('Protocol check:', {
    original: urlObj.protocol,
    cleaned: protocol,
    cleanedLength: protocol.length,
  });
  
  // Use original path with preserved encoding (important for ARN with encoded characters like %3A)
  // The AWS SDK expects the path as it appears in the URL (with encoding preserved)
  console.log('Path encoding check:', {
    originalUrl: url,
    decodedPathname: urlObj.pathname,
    decodedSearch: urlObj.search,
    originalPathWithQuery: originalPathWithQuery,
    pathsMatch: (urlObj.pathname + urlObj.search) === originalPathWithQuery,
  });
  
  const request = new HttpRequest({
    method,
    protocol: protocol, // 'https' (not 'https:')
    hostname: urlObj.hostname,
    path: originalPathWithQuery, // Use original encoded path+query
    headers: normalizedHeaders,
    body: method !== 'GET' && bodyString ? bodyString : undefined,
  });
  
  // Log after request creation to see if SDK modified it
  console.log('Request before signing:', {
    method: request.method,
    protocol: request.protocol,
    protocolLength: request.protocol?.length,
    protocolType: typeof request.protocol,
    hostname: request.hostname,
    path: request.path,
    pathLength: request.path?.length,
    headers: request.headers,
    headerCount: Object.keys(request.headers || {}).length,
    bodyLength: request.body ? String(request.body).length : 0,
    bodyPreview: request.body ? String(request.body).substring(0, 100) : 'none',
  });
  
  // Sign the request
  const signedRequest = await signer.sign(request);
  
  console.log('Signed request:', {
    method: signedRequest.method,
    headers: signedRequest.headers,
    bodyLength: signedRequest.body ? String(signedRequest.body).length : 0,
    bodyType: signedRequest.body ? typeof signedRequest.body : 'none',
  });
  
  // Convert signed request headers to plain object for fetch()
  // CRITICAL: Include ALL headers from signedRequest.headers exactly as they are
  // Don't filter or reorder - use the headers exactly as returned by the SDK
  const fetchHeaders: Record<string, string> = {};
  
  // Extract ALL headers from signed request in the order they appear
  // The SDK has already calculated the signature with these headers in this exact format
  Object.entries(signedRequest.headers).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      // Handle array values (e.g., ['value1', 'value2'])
      const headerValue = Array.isArray(value) ? value.join(', ') : String(value);
      // Use the exact key case from SDK - don't modify it
      // CRITICAL: Include Authorization header with exact case
      fetchHeaders[key] = headerValue;
    }
  });
  
  // Log to verify Authorization header is included
  console.log('Authorization header check:', {
    hasAuthorization: 'authorization' in fetchHeaders || 'Authorization' in fetchHeaders,
    authorizationKey: Object.keys(fetchHeaders).find(k => k.toLowerCase() === 'authorization'),
    allHeaderKeys: Object.keys(fetchHeaders),
  });
  
  // Log signed headers for debugging
  console.log('Signed headers from SDK:', signedRequest.headers);
  console.log('Headers being sent to fetch:', fetchHeaders);
  
  // CRITICAL: Use the exact body from the signed request
  // The body that was signed must match exactly what we send
  // Convert signed body to string if needed
  let signedBody: string | undefined;
  if (signedRequest.body !== undefined && signedRequest.body !== null) {
    // The SDK returns the body as-is (string) after signing
    signedBody = typeof signedRequest.body === 'string' 
      ? signedRequest.body 
      : String(signedRequest.body);
  } else if (method !== 'GET' && bodyString) {
    // Fallback to original body string if SDK didn't return it
    signedBody = bodyString;
  }
  
  // Log body comparison for debugging
  console.log('Body comparison:', {
    originalBody: bodyString ? bodyString.substring(0, 100) : 'none',
    signedBody: signedBody ? signedBody.substring(0, 100) : 'none',
    bodiesMatch: bodyString === signedBody,
    originalLength: bodyString ? bodyString.length : 0,
    signedLength: signedBody ? signedBody.length : 0,
  });
  
  // Verify all signed headers are included
  const signedHeaderNames = Object.keys(signedRequest.headers)
    .filter(key => signedRequest.headers[key] !== undefined && signedRequest.headers[key] !== null)
    .map(key => key.toLowerCase());
  const fetchHeaderNames = Object.keys(fetchHeaders).map(key => key.toLowerCase());
  
  console.log('Header verification:', {
    signedHeaderNames,
    fetchHeaderNames,
    allSignedHeadersIncluded: signedHeaderNames.every(h => fetchHeaderNames.includes(h)),
    extraHeadersInFetch: fetchHeaderNames.filter(h => !signedHeaderNames.includes(h)),
    missingHeadersInFetch: signedHeaderNames.filter(h => !fetchHeaderNames.includes(h)),
  });
  
  // Construct the exact URL that was used for signing
  // CRITICAL: Use the same URL format (protocol + hostname + path) that was signed
  const signedUrl = `${urlObj.protocol}//${urlObj.hostname}${originalPathWithQuery}`;
  
  // Log final request details
  console.log('Final fetch request:', {
    originalUrl: url,
    signedUrl: signedUrl,
    urlsMatch: url === signedUrl,
    method: signedRequest.method,
    headers: fetchHeaders,
    headerCount: Object.keys(fetchHeaders).length,
    bodyLength: signedBody ? signedBody.length : 0,
    bodyPreview: signedBody ? signedBody.substring(0, 100) : 'none',
  });
  
  // Return signed request details as plain object (not Request object)
  // CRITICAL: Use the exact URL that was signed (with preserved encoding)
  return {
    url: signedUrl, // Use the URL we constructed for signing
    method: signedRequest.method,
    headers: fetchHeaders,
    body: signedBody,
  };
}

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
 * Execute a natural language query using Bedrock AgentCore
 * POST to Bedrock AgentCore Runtime endpoint
 * 
 * Note: This endpoint requires AWS SigV4 authentication. 
 * For browser-based calls, authentication should be handled via:
 * 1. AWS SDK with credentials configured
 * 2. Backend proxy that handles SigV4 signing
 * 3. API Gateway with IAM authentication
 */
export async function executeQuery(request: QueryRequest): Promise<QueryResponse> {
  const sessionId = request.sessionId || generateSessionId();
  // Match Python's json.dumps() output exactly - ensure same key order and formatting
  // Python: {'question_id': None, 'question': question}
  const requestBodyForProxy = JSON.stringify({
    question_id: null,
    question: request.query,
    session_id: sessionId, // Include session_id in body for proxy
  }, null, 0);
  
  const requestBodyForDirect = JSON.stringify({
    question_id: null,
    question: request.query,
  }, null, 0); // No pretty-printing, compact format (matches Python's default)
  
  try {
    let response: Response;
    
    if (USE_PROXY) {
      // Use proxy server (handles SigV4 signing on backend)
      console.log('Using proxy server:', PROXY_ENDPOINT);
      response = await fetch(PROXY_ENDPOINT, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: requestBodyForProxy,
        signal: AbortSignal.timeout(API_TIMEOUT),
      });
    } else {
      // Direct signing (client-side SigV4)
      const signedRequest = await signRequest(
        BEDROCK_AGENTCORE_ENDPOINT,
        'POST',
        requestBodyForDirect,
        {
          'Content-Type': 'application/json',
          'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': sessionId,
        }
      );
      
      // Use signed request details directly with fetch()
      response = await fetch(signedRequest.url, {
        method: signedRequest.method,
        headers: signedRequest.headers,
        body: signedRequest.body,
        signal: AbortSignal.timeout(API_TIMEOUT),
      });
    }

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.message || `HTTP error! status: ${response.status}`);
    }

    // Parse Bedrock AgentCore response format
    const bedrockResponse = await response.json();
    return transformBedrockResponse(bedrockResponse);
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
 * Bedrock AgentCore API Response (raw format from backend)
 */
interface BedrockAgentCoreResponse {
  query: string;
  data: any[];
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
      chart_data?: {
        // New format from Bedrock AgentCore
        data?: Array<Record<string, any>>;
        dataKeys?: Array<{
          key: string;
          name: string;
          stroke?: string;
          fill?: string;
        }>;
        xAxisKey?: string;
        xAxisLabel?: string;
        yAxisLabel?: string;
        // Legacy format (for backward compatibility)
        labels?: string[];
        datasets?: Array<{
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
 * GET /questions
 * 
 * Returns list of FAQ questions with IDs from DynamoDB
 * Endpoint: https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod/questions
 */
export async function getFaqQueries(): Promise<FaqQuestion[]> {
  const url = `${API_BASE_URL}/questions`;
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
      console.error('FAQ Questions API error response:', response.status, errorText);
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    console.log('FAQ Questions API response:', data);
    
    // Backend returns: { queries: [{ id: "faq_001", question: "..." }, ...] }
    const queries = data.queries || [];
    console.log('Parsed FAQ queries:', queries);
    
    // Ensure we have the correct structure
    const formattedQueries: FaqQuestion[] = queries.map((q: any) => ({
      id: q.id || '',
      question: q.question || ''
    }));
    
    return formattedQueries;
  } catch (error) {
    console.error('Error getting FAQ queries:', error);
    console.error('API_BASE_URL:', API_BASE_URL);
    console.error('Full URL attempted:', url);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Transform Bedrock AgentCore response to QueryResponse format
 */
function transformBedrockResponse(bedrockResponse: BedrockAgentCoreResponse): QueryResponse {
  return {
    success: true,
    data: {
      sqlQuery: bedrockResponse.query || '',
      tableData: bedrockResponse.data || [],
      summary: {},
      visualization: bedrockResponse.visualization ? {
        status: bedrockResponse.visualization.status || 'complete',
        kpis: bedrockResponse.visualization.kpis,
        data: bedrockResponse.visualization.data,
        visualization: bedrockResponse.visualization.visualization ? {
          ...bedrockResponse.visualization.visualization,
          // chart_data can be in new format (data, dataKeys) or old format (labels, datasets)
          chart_data: bedrockResponse.visualization.visualization.chart_data as any,
        } : undefined,
        insights: bedrockResponse.visualization.insights,
        metadata: bedrockResponse.visualization.metadata,
      } : undefined,
      insights: bedrockResponse.visualization?.insights?.key_findings || [],
    },
    metadata: {
      executionTime: 0,
      tokensUsed: 0,
      cost: 0,
    },
  };
}

/**
 * Execute FAQ query by ID using Bedrock AgentCore
 * POST to Bedrock AgentCore Runtime endpoint
 * 
 * Note: This endpoint requires AWS SigV4 authentication.
 * For browser-based calls, authentication should be handled via:
 * 1. AWS SDK with credentials configured
 * 2. Backend proxy that handles SigV4 signing
 * 3. API Gateway with IAM authentication
 */
export async function executeFaqById(questionId: string): Promise<QueryResponse> {
  const sessionId = generateSessionId();
  // Match Python's json.dumps() output exactly - ensure same key order and formatting
  // Python: {'question_id': question_id, 'question': None}
  const requestBodyForProxy = JSON.stringify({
    question_id: questionId,
    question: null,
    session_id: sessionId, // Include session_id in body for proxy
  }, null, 0);
  
  const requestBodyForDirect = JSON.stringify({
    question_id: questionId,
    question: null,
  }, null, 0); // No pretty-printing, compact format (matches Python's default)
  
  console.log('Executing FAQ query:', questionId);
  console.log('Using proxy:', USE_PROXY ? PROXY_ENDPOINT : 'Direct signing');
  console.log('Session ID:', sessionId);
  
  try {
    let response: Response;
    
    if (USE_PROXY) {
      // Use proxy server (handles SigV4 signing on backend)
      console.log('Using proxy server:', PROXY_ENDPOINT);
      response = await fetch(PROXY_ENDPOINT, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: requestBodyForProxy,
        signal: AbortSignal.timeout(API_TIMEOUT),
      });
    } else {
      // Direct signing (client-side SigV4)
      const signedRequest = await signRequest(
        BEDROCK_AGENTCORE_ENDPOINT,
        'POST',
        requestBodyForDirect,
        {
          'Content-Type': 'application/json',
          'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': sessionId,
        }
      );
      
      // Use signed request details directly with fetch()
      response = await fetch(signedRequest.url, {
        method: signedRequest.method,
        headers: signedRequest.headers,
        body: signedRequest.body,
        signal: AbortSignal.timeout(API_TIMEOUT),
      });
    }

    if (!response.ok) {
      const errorText = await response.text().catch(() => '');
      console.error('Bedrock AgentCore error response:', response.status, errorText);
      throw new Error(`HTTP error! status: ${response.status} - ${errorText}`);
    }

    const bedrockResponse = await response.json();
    console.log('Bedrock AgentCore response received:', bedrockResponse);
    
    return transformBedrockResponse(bedrockResponse);
  } catch (error) {
    console.error('Error executing FAQ query:', error);
    console.error('Full error details:', {
      message: error instanceof Error ? error.message : String(error),
      endpoint: BEDROCK_AGENTCORE_ENDPOINT,
      questionId: questionId,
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

