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
          // New Bedrock AgentCore format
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
          // Legacy Chart.js format (for backward compatibility)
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
    // Root-level insights object (backend sends insights at root level)
    insights?: {
      key_findings?: string[];
      strategic_analysis?: string[];
      recommendations?: Array<{
        category: string;
        text: string;
        color: string;
        why?: string;
        priority?: 'high' | 'medium' | 'low';
        metrics?: {
          impact?: string;
          deviation?: string;
        };
        actions?: string[];
      }>;
    };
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

