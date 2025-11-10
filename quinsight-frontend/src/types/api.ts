/**
 * TypeScript Types for API
 * 
 * These types define the structure of data exchanged with the backend API.
 * Backend team should ensure their API responses match these types.
 */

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
      type: string;
      description: string;
      chartData?: any[];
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

export interface ExecutionStep {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'completed' | 'error';
  message?: string;
}

export interface PipelineResponse {
  steps: ExecutionStep[];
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

export interface ConversationMessage {
  id: string;
  type: 'user' | 'assistant-pipeline' | 'assistant-query' | 'assistant-data' | 'assistant-visualization' | 'assistant-insights';
  content: string;
  data?: any;
  timestamp: Date;
}

