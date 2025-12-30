/**
 * Utility functions for extracting session metrics
 * from agent_metrics_combined in query responses
 * Note: Backend provides cumulative totals, so we use values directly (no accumulation needed)
 */

import { SessionMetrics } from '../services/api';

/**
 * Interface for agent_metrics_combined from backend response
 */
export interface AgentMetricsCombined {
  total_duration?: number;
  total_cycles?: number;
  total_tokens?: {
    input?: number;
    output?: number;
    total?: number;
  };
  total_latency_ms?: number;
  agent_count?: number;
  agents?: string[];
  total_questions?: number;
  cost?: {
    input_cost?: number;
    output_cost?: number;
    total_cost?: number;
  };
}

/**
 * Extract metrics from agent_metrics_combined
 * Returns partial SessionMetrics (without questionsAsked - that's tracked on frontend)
 * Backend provides cumulative totals for tokens and costs
 */
export function extractMetricsFromAgentMetrics(
  agentMetrics?: AgentMetricsCombined
): Omit<SessionMetrics, 'questionsAsked'> {
  if (!agentMetrics) {
    return {
      inputTokens: 0,
      outputTokens: 0,
      cost: {
        bedrock: 0,
        llm: 0,
        redshift: 0,
        infrastructure: 0,
        total: 0,
      },
    };
  }

  return {
    inputTokens: agentMetrics.total_tokens?.input || 0,
    outputTokens: agentMetrics.total_tokens?.output || 0,
    cost: {
      bedrock: agentMetrics.cost?.total_cost || 0,
      llm: 0, // Not used currently
      redshift: 0, // Not used currently
      infrastructure: 0, // Not used currently
      total: agentMetrics.cost?.total_cost || 0,
    },
  };
}

/**
 * Create initial empty session metrics
 */
export function createEmptySessionMetrics(): SessionMetrics {
  return {
    questionsAsked: 0,
    inputTokens: 0,
    outputTokens: 0,
    cost: {
      bedrock: 0,
      llm: 0,
      redshift: 0,
      infrastructure: 0,
      total: 0,
    },
  };
}

