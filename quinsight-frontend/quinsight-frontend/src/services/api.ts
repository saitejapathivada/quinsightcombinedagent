/**
 * API Service Layer
 * 
 * This file contains all API calls to the backend.
 * Backend team should implement these endpoints and update the base URL in .env
 */

// API Configuration
// API Base URL for FAQ Questions endpoint
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 
  'https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod';
  
// Bedrock AgentCore Runtime endpoint (direct)
const BEDROCK_AGENTCORE_ENDPOINT = import.meta.env.VITE_BEDROCK_AGENTCORE_ENDPOINT || 
  'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT';

// Log configuration on load
console.log('API Configuration:', {
  API_BASE_URL,
  BEDROCK_AGENTCORE_ENDPOINT,
  authMethod: 'Azure AD Bearer Token (All Endpoints)',
  env: {
    VITE_API_BASE_URL: import.meta.env.VITE_API_BASE_URL,
    VITE_BEDROCK_AGENTCORE_ENDPOINT: import.meta.env.VITE_BEDROCK_AGENTCORE_ENDPOINT,
  }
});

// Import app configuration for timeouts and retries
import { APP_CONFIG } from '../config/app';

// Helper function to get headers with Azure AD bearer token
async function getAuthHeaders(includeAcceptHeader: boolean = false): Promise<Record<string, string>> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  
  // Add Accept header for SSE streams if requested
  if (includeAcceptHeader) {
    headers['Accept'] = 'text/event-stream';
  }
  
  try {
    // Import getAccessToken from auth service
    const { getAccessToken } = await import('./auth');
    const token = await getAccessToken();
    
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    } else {
      console.warn('No access token available for API request');
    }
  } catch (error) {
    console.error('Error getting access token:', error);
    // Continue without token - backend will return 401 if auth is required
  }
  
  return headers;
}

// Helper function to get active role ID from session storage
// This function is called synchronously, so we use dynamic import to avoid circular dependencies
async function getActiveRoleId(): Promise<string | null> {
  try {
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    return selectedRole ? selectedRole.id : null;
  } catch (error) {
    console.error('Error getting active role:', error);
    return null;
  }
}

// Helper function to add Bedrock-specific headers (Session ID, Trace ID, Custom Role, and Custom User ID)
async function addBedrockHeaders(
  headers: Record<string, string>, 
  sessionId: string, 
  traceId: string
): Promise<Record<string, string>> {
  // Add Bedrock AgentCore Runtime Session ID header (uses existing sessionId)
  headers['X-Amzn-Bedrock-AgentCore-Runtime-Session-Id'] = sessionId;
  
  // Add Bedrock Trace ID header (unique per request)
  headers['X-Amzn-Trace-Id'] = traceId;
  
  // Add Custom Session ID header for Langfuse (same value as Session-Id)
  headers['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id'] = sessionId;
  
  // Add Custom Trace ID header for Langfuse (same value as Trace-Id)
  headers['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id'] = traceId;
  
  // Add Custom Role header (using role name like "Personal Loans" or "Credit")
  try {
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    if (selectedRole) {
      // Use role name (e.g., "Personal Loans", "Credit")
      headers['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role'] = selectedRole.name;
    }
  } catch (error) {
    console.warn('Failed to get selected role for Custom-Role header:', error);
  }
  
  // Add Custom User ID header (using oid from JWT token)
  try {
    const { getUserOid } = await import('./auth');
    const userOid = getUserOid();
    if (userOid) {
      headers['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid'] = userOid;
    }
  } catch (error) {
    console.warn('Failed to get user OID for Custom-Userid header:', error);
  }
  
  console.log('Added Bedrock headers:', {
    sessionId: sessionId.substring(0, 20) + '...',
    traceId: traceId.substring(0, 20) + '...',
    customRole: headers['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role'] || 'not set',
    customUserid: headers['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid'] || 'not set',
  });
  
  return headers;
}

// Helper function to read Server-Sent Events (SSE) stream
async function readSSEStream(
  response: Response,
  onProgress?: PipelineProgressCallback,
  onSupervisorStream?: SupervisorStreamCallback,
  onAgentThinking?: AgentThinkingCallback
): Promise<QueryResponse> {
  // Check if body exists and is readable
  if (!response.body) {
    throw new Error('Response body is null or undefined');
  }
  
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  
  let buffer = '';
  let accumulatedData = '';
  let allLines: string[] = [];
  let hasReceivedData = false;
  let hasReceivedSupervisorMessages = false;
  let supervisorStreamComplete = false;
  
  // Accumulate results from tool execution events
  let toolResultQuery: string | null = null;
  let toolResultData: any[] | null = null;
  let toolResultVisualization: any | null = null;
  
  try {
    let readAttempts = 0;
    const maxReadAttempts = 10000; // Prevent infinite loop
    
    while (readAttempts < maxReadAttempts) {
      readAttempts++;
      const { done, value } = await reader.read();
      
      if (done) {
        console.log('SSE stream completed', {
          hasReceivedData,
          bufferLength: buffer.length,
          accumulatedLength: accumulatedData.length,
          linesCount: allLines.length,
          readAttempts,
          wasEmpty: !hasReceivedData && buffer.length === 0,
        });
        
        // If we haven't received any data and buffer is empty, the stream truly had no data
        if (!hasReceivedData && buffer.length === 0 && accumulatedData.length === 0) {
          // Log detailed diagnostics before throwing
          console.error('SSE Stream Diagnostics:', {
            responseStatus: '200 OK',
            contentType: 'text/event-stream',
            bodyExists: true,
            readAttempts,
            streamCompletedImmediately: readAttempts === 1,
          });
        }
        break;
      }
      
      hasReceivedData = true;
      
      // Decode the chunk and add to buffer
      const chunk = decoder.decode(value, { stream: true });
      buffer += chunk;
      
      console.log('SSE chunk received:', {
        chunkLength: chunk.length,
        chunkPreview: chunk.substring(0, 200),
        totalBufferLength: buffer.length,
      });
      
      // Process complete lines (SSE format uses newlines)
      const lines = buffer.split('\n');
      buffer = lines.pop() || ''; // Keep incomplete line in buffer
      
      for (const line of lines) {
        allLines.push(line);
        const trimmed = line.trim();
        
        if (!trimmed) {
          continue;
        }
        
        console.log('Processing SSE line:', trimmed.substring(0, 100));
        
        // Skip SSE event type lines
        if (trimmed.startsWith('event:') || trimmed.startsWith('id:')) {
          continue;
        }
        
        // Handle "data: {...}" format
        if (trimmed.startsWith('data: ')) {
          const jsonStr = trimmed.substring(6).trim(); // Remove "data: " prefix
          
          if (jsonStr) {
            console.log('Extracted JSON from data line:', jsonStr.substring(0, 200));
            
            // Try to parse if it looks like complete JSON
            try {
              const parsed = JSON.parse(jsonStr);
              
              // Check the event type
              if (parsed.type === 'pipeline_progress') {
                // Handle pipeline progress event (old format with type at top level)
                console.log('[PIPELINE_PROGRESS] Pipeline progress event (old format):', parsed);
                if (onProgress) {
                  onProgress(parsed as PipelineProgressEvent);
                }
                // Continue reading stream
                continue;
              } else if (parsed.event_type === 'pipeline_progress') {
                // Handle pipeline progress event (new format with event_type and data nested)
                console.log('[PIPELINE_PROGRESS] Pipeline progress event (new format):', parsed.data);
                if (onProgress && parsed.data) {
                  // Extract the data and add the type field for consistency
                  // Include result object for FAQ/Saved Query paths (contains query and data)
                  const progressEvent: PipelineProgressEvent = {
                    type: 'pipeline_progress',
                    stage: parsed.data.stage,
                    status: parsed.data.status,
                    message: parsed.data.message,
                    result: parsed.data.result,  // Include result for FAQ/Saved Query progressive rendering
                  };
                  onProgress(progressEvent);
                }
                // Continue reading stream
                continue;
              } else if (parsed.event_type === 'agent_thinking') {
                // Handle agent thinking events - surfaces agent reasoning to frontend
                console.log('[AGENT_THINKING] Agent thinking event:', parsed.data);
                if (onAgentThinking && parsed.data) {
                  onAgentThinking(parsed as AgentThinkingEvent);
                }
                // Continue reading stream
                continue;
              } else if (parsed.event_type === 'streaming_event') {
                // Handle streaming events (tool usage)
                console.log('[STREAMING_EVENT] Streaming event received:', parsed.data);
                
                // Extract tool name from streaming event
                let toolName = null;
                if (parsed.data?.current_tool_use?.name) {
                  toolName = parsed.data.current_tool_use.name;
                } else if (parsed.data?.event?.contentBlockStart?.start?.toolUse?.name) {
                  toolName = parsed.data.event.contentBlockStart.start.toolUse.name;
                }
                
                // Map tool names to stages and create synthetic progress events
                if (toolName && onProgress) {
                  const stageMapping: Record<string, { stage: PipelineProgressEvent['stage'], message: string }> = {
                    'metadata_agent_tool': { stage: 'metadata', message: 'Analyzing metadata and schema' },
                    'query_exec_agent_tool': { stage: 'sql', message: 'Generating and executing SQL query' },
                    'visualization_agent_tool': { stage: 'results', message: 'Creating visualization' }
                  };
                  
                  const stageInfo = stageMapping[toolName];
                  if (stageInfo) {
                    // Create synthetic progress event
                    const syntheticProgress: PipelineProgressEvent = {
                      type: 'pipeline_progress',
                      stage: stageInfo.stage,
                      status: 'in_progress',
                      message: stageInfo.message
                    };
                    console.log('[PIPELINE_PROGRESS] Generated synthetic progress event from streaming_event:', syntheticProgress);
                    onProgress(syntheticProgress);
                  }
                }
                
                // Also pass to supervisor stream handler if present
                if (onSupervisorStream) {
                  onSupervisorStream(parsed as SupervisorStreamEvent);
                }
                // Continue reading stream
                continue;
              } else if (parsed.event_type === 'tool_execution_result') {
                // Handle tool execution result events
                console.log('[TOOL_EXECUTION] Tool execution result received:', parsed.tool_name, parsed.data?.status);
                
                const toolEvent = parsed as ToolExecutionResultEvent;
                
                // Extract query from query_exec_agent_tool
                if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.query) {
                  toolResultQuery = toolEvent.data.result.query;
                  console.log('[TOOL_EXECUTION] Extracted SQL query:', toolResultQuery.substring(0, 100));
                  
                  // Create synthetic progress event for SQL completion
                  if (onProgress) {
                    onProgress({
                      type: 'pipeline_progress',
                      stage: 'sql',
                      status: 'completed',
                      message: 'SQL query generated',
                      query: toolResultQuery
                    });
                  }
                }
                
                // Extract data from query_exec_agent_tool
                if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.data) {
                  toolResultData = toolEvent.data.result.data;
                  console.log('[TOOL_EXECUTION] Extracted data rows:', toolResultData?.length || 0);
                  
                  // Create synthetic progress event for execution completion
                  if (onProgress) {
                    onProgress({
                      type: 'pipeline_progress',
                      stage: 'execution',
                      status: 'completed',
                      message: `Query executed, returned ${toolResultData?.length || 0} rows`,
                      rows: toolResultData?.length || 0
                    });
                  }
                }
                
                // Extract visualization from visualization_agent_tool
                if (toolEvent.tool_name === 'visualization_agent_tool' && toolEvent.data?.result?.visualization) {
                  toolResultVisualization = toolEvent.data.result.visualization;
                  console.log('[TOOL_EXECUTION] Extracted visualization:', toolResultVisualization?.type || toolResultVisualization?.chart_type);
                  
                  // Create synthetic progress event for results completion
                  if (onProgress) {
                    onProgress({
                      type: 'pipeline_progress',
                      stage: 'results',
                      status: 'completed',
                      message: 'Visualization generated successfully'
                    });
                  }
                }
                
                // Pass to supervisor stream handler if present
                if (onSupervisorStream) {
                  onSupervisorStream(parsed as SupervisorStreamEvent);
                }
                // Continue reading stream
                continue;
              } else if (parsed.event_type && parsed.event_type.startsWith('supervisor_')) {
                // Handle supervisor streaming events
                console.log('[SUPERVISOR_STREAM] Supervisor stream event:', parsed.event_type, parsed);
                hasReceivedSupervisorMessages = true;

                // Check if this is a completion event (either stop or final message)
                if (parsed.event_type === 'supervisor_message_stop' || parsed.event_type === 'supervisor_message') {
                  supervisorStreamComplete = true;
                }

                // Extract reasoning content (extended thinking) from supervisor_message events
                if (parsed.event_type === 'supervisor_message' && parsed.data?.content && onAgentThinking) {
                  const content = parsed.data.content;
                  if (Array.isArray(content)) {
                    for (const block of content) {
                      // Check for extended thinking/reasoning content
                      if (block.reasoningContent?.reasoningText?.text) {
                        const thinkingText = block.reasoningContent.reasoningText.text;
                        console.log('[EXTENDED_THINKING] Reasoning content detected:', thinkingText.substring(0, 100));
                        const thinkingEvent: AgentThinkingEvent = {
                          event_type: 'agent_thinking',
                          source: 'supervisor_agent',
                          timestamp: parsed.timestamp || Date.now(),
                          data: {
                            agent: 'supervisor',
                            thinking: thinkingText
                          },
                          metadata: parsed.metadata || { request_id: 'unknown', session_id: 'unknown' }
                        };
                        onAgentThinking(thinkingEvent);
                      }
                    }
                  }
                }

                // Extract tool calls from supervisor_message events to track pipeline progress
                if (parsed.event_type === 'supervisor_message' && parsed.data?.content && onProgress) {
                  const content = parsed.data.content;
                  if (Array.isArray(content)) {
                    for (const block of content) {
                      if (block.toolUse && block.toolUse.name) {
                        const toolName = block.toolUse.name;
                        console.log('[SUPERVISOR_MESSAGE] Tool call detected:', toolName);

                        // Map tool names to pipeline stages
                        const stageMapping: Record<string, { stage: PipelineProgressEvent['stage'], message: string }> = {
                          'metadata_agent_tool': { stage: 'metadata', message: 'Analyzing metadata and schema' },
                          'query_exec_agent_tool': { stage: 'sql', message: 'Generating and executing SQL query' },
                          'visualization_agent_tool': { stage: 'results', message: 'Creating visualization' }
                        };

                        const stageInfo = stageMapping[toolName];
                        if (stageInfo) {
                          const syntheticProgress: PipelineProgressEvent = {
                            type: 'pipeline_progress',
                            stage: stageInfo.stage,
                            status: 'in_progress',
                            message: stageInfo.message
                          };
                          console.log('[PIPELINE_PROGRESS] Generated from supervisor_message tool call:', syntheticProgress);
                          onProgress(syntheticProgress);
                        }
                      } else if (block.toolResult && block.toolResult.status === 'success') {
                        // Tool completed successfully - try to mark stage as completed
                        console.log('[SUPERVISOR_MESSAGE] Tool result received:', block.toolResult.toolUseId);
                      }
                    }
                  }
                }

                if (onSupervisorStream) {
                  onSupervisorStream(parsed as SupervisorStreamEvent);
                }
                // Continue reading stream
                continue;
              } else if (parsed.type === 'final_response' || parsed.event_type === 'final_response') {
                // Handle final response event (supports both 'type' and 'event_type' keys)
                // When event_type is 'final_response', data is nested inside parsed.data
                // When type is 'final_response', data is at the root level
                const responseData = parsed.event_type === 'final_response' && parsed.data && typeof parsed.data === 'object' && !Array.isArray(parsed.data) && parsed.data.query !== undefined
                  ? parsed.data
                  : parsed;

                console.log('[FINAL_RESPONSE] Final response event received:', {
                  hasQuery: !!responseData.query,
                  hasData: !!responseData.data,
                  hasVisualization: !!responseData.visualization,
                  hasInsights: !!responseData.insights,
                  hasAgentMetrics: !!responseData.agent_metrics_combined,
                  isNested: responseData !== parsed,
                });
                // Send final_response through onSupervisorStream callback for UI to display structured messages
                // This replaces the supervisor_message event which is no longer sent by the backend
                if (onSupervisorStream) {
                  console.log('[FINAL_RESPONSE] Sending final_response through supervisor stream callback for UI display');
                  const finalResponseEvent: FinalResponseStreamEvent = {
                    event_type: 'final_response',
                    source: 'orchestrator',
                    timestamp: responseData.timestamp || Date.now(),
                    data: responseData,
                    metadata: parsed.metadata || {}
                  };
                  onSupervisorStream(finalResponseEvent);
                }

                // Transform the final response to QueryResponse format
                const bedrockResponse: BedrockAgentCoreResponse = {
                  query: responseData.query,
                  data: responseData.data || [],
                  agent_metrics_combined: responseData.agent_metrics_combined,
                  insights: responseData.insights,
                  visualization: responseData.visualization,
                  message: responseData.message,  // Include message field from backend
                };
                const transformed = transformBedrockResponse(bedrockResponse);
                console.log('Transformed Response:', transformed);
                return transformed;
              } else if (parsed.query !== undefined && Array.isArray(parsed.data)) {
                // Legacy format (backward compatibility) - must have query string AND data array
                // This prevents false positives from pipeline_progress events which have event_type and data fields
                console.log('Legacy Bedrock response format detected');
                const transformed = transformBedrockResponse(parsed);
                console.log('Transformed Response:', transformed);
                return transformed;
              }
              
              // If it's not a recognized type, accumulate for later parsing
              accumulatedData += jsonStr;
            } catch (e) {
              console.log('JSON parse failed for single line, will try accumulated:', e);
              // Not complete JSON in this line, might be chunked
              accumulatedData += jsonStr;
            }
          }
        } else if (trimmed.startsWith('{')) {
          // JSON without "data: " prefix (legacy format)
          console.log('Found JSON line without data prefix:', trimmed.substring(0, 200));
          try {
            const parsed = JSON.parse(trimmed);
            
            // Check the event type
            if (parsed.type === 'pipeline_progress') {
              console.log('[PIPELINE_PROGRESS] Pipeline progress event (no data prefix, old format):', parsed);
              if (onProgress) {
                onProgress(parsed as PipelineProgressEvent);
              }
              continue;
            } else if (parsed.event_type === 'pipeline_progress') {
              // Handle pipeline progress event (new format with event_type and data nested)
              console.log('[PIPELINE_PROGRESS] Pipeline progress event (no data prefix, new format):', parsed.data);
              if (onProgress && parsed.data) {
                // Extract the data and add the type field for consistency
                // Include result object for FAQ/Saved Query paths (contains query and data)
                const progressEvent: PipelineProgressEvent = {
                  type: 'pipeline_progress',
                  stage: parsed.data.stage,
                  status: parsed.data.status,
                  message: parsed.data.message,
                  result: parsed.data.result,  // Include result for FAQ/Saved Query progressive rendering
                };
                onProgress(progressEvent);
              }
              continue;
            } else if (parsed.event_type === 'agent_thinking') {
              // Handle agent thinking events (no data prefix) - surfaces agent reasoning to frontend
              console.log('[AGENT_THINKING] Agent thinking event (no data prefix):', parsed.data);
              if (onAgentThinking && parsed.data) {
                onAgentThinking(parsed as AgentThinkingEvent);
              }
              continue;
            } else if (parsed.event_type === 'streaming_event') {
              // Handle streaming events (tool usage) - no data prefix
              console.log('[STREAMING_EVENT] Streaming event received (no data prefix):', parsed.data);
              
              // Extract tool name from streaming event
              let toolName = null;
              if (parsed.data?.current_tool_use?.name) {
                toolName = parsed.data.current_tool_use.name;
              } else if (parsed.data?.event?.contentBlockStart?.start?.toolUse?.name) {
                toolName = parsed.data.event.contentBlockStart.start.toolUse.name;
              }
              
              // Map tool names to stages and create synthetic progress events
              if (toolName && onProgress) {
                const stageMapping: Record<string, { stage: PipelineProgressEvent['stage'], message: string }> = {
                  'metadata_agent_tool': { stage: 'metadata', message: 'Analyzing metadata and schema' },
                  'query_exec_agent_tool': { stage: 'sql', message: 'Generating and executing SQL query' },
                  'visualization_agent_tool': { stage: 'results', message: 'Creating visualization' }
                };
                
                const stageInfo = stageMapping[toolName];
                if (stageInfo) {
                  // Create synthetic progress event
                  const syntheticProgress: PipelineProgressEvent = {
                    type: 'pipeline_progress',
                    stage: stageInfo.stage,
                    status: 'in_progress',
                    message: stageInfo.message
                  };
                  console.log('[PIPELINE_PROGRESS] Generated synthetic progress event from streaming_event (no data prefix):', syntheticProgress);
                  onProgress(syntheticProgress);
                }
              }
              
              // Also pass to supervisor stream handler if present
              if (onSupervisorStream) {
                onSupervisorStream(parsed as SupervisorStreamEvent);
              }
              continue;
            } else if (parsed.event_type === 'tool_execution_result') {
              // Handle tool execution result events (no data prefix)
              console.log('[TOOL_EXECUTION] Tool execution result received (no data prefix):', parsed.tool_name, parsed.data?.status);
              
              const toolEvent = parsed as ToolExecutionResultEvent;
              
              // Extract query from query_exec_agent_tool
              if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.query) {
                toolResultQuery = toolEvent.data.result.query;
                console.log('[TOOL_EXECUTION] Extracted SQL query (no data prefix):', toolResultQuery.substring(0, 100));
                
                // Create synthetic progress event for SQL completion
                if (onProgress) {
                  onProgress({
                    type: 'pipeline_progress',
                    stage: 'sql',
                    status: 'completed',
                    message: 'SQL query generated',
                    query: toolResultQuery
                  });
                }
              }
              
              // Extract data from query_exec_agent_tool
              if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.data) {
                toolResultData = toolEvent.data.result.data;
                console.log('[TOOL_EXECUTION] Extracted data rows (no data prefix):', toolResultData?.length || 0);
                
                // Create synthetic progress event for execution completion
                if (onProgress) {
                  onProgress({
                    type: 'pipeline_progress',
                    stage: 'execution',
                    status: 'completed',
                    message: `Query executed, returned ${toolResultData?.length || 0} rows`,
                    rows: toolResultData?.length || 0
                  });
                }
              }
              
              // Extract visualization from visualization_agent_tool
              if (toolEvent.tool_name === 'visualization_agent_tool' && toolEvent.data?.result?.visualization) {
                toolResultVisualization = toolEvent.data.result.visualization;
                console.log('[TOOL_EXECUTION] Extracted visualization (no data prefix):', toolResultVisualization?.type || toolResultVisualization?.chart_type);
                
                // Create synthetic progress event for results completion
                if (onProgress) {
                  onProgress({
                    type: 'pipeline_progress',
                    stage: 'results',
                    status: 'completed',
                    message: 'Visualization generated successfully'
                  });
                }
              }
              
              // Pass to supervisor stream handler if present
              if (onSupervisorStream) {
                onSupervisorStream(parsed as SupervisorStreamEvent);
              }
              continue;
            } else if (parsed.event_type && parsed.event_type.startsWith('supervisor_')) {
              // Handle supervisor streaming events (no data prefix)
              console.log('[SUPERVISOR_STREAM] Supervisor stream event (no data prefix):', parsed.event_type, parsed);
              hasReceivedSupervisorMessages = true;

              // Check if this is a completion event (either stop or final message)
              if (parsed.event_type === 'supervisor_message_stop' || parsed.event_type === 'supervisor_message') {
                supervisorStreamComplete = true;
              }

              // Extract reasoning content (extended thinking) from supervisor_message events (no data prefix)
              if (parsed.event_type === 'supervisor_message' && parsed.data?.content && onAgentThinking) {
                const content = parsed.data.content;
                if (Array.isArray(content)) {
                  for (const block of content) {
                    // Check for extended thinking/reasoning content
                    if (block.reasoningContent?.reasoningText?.text) {
                      const thinkingText = block.reasoningContent.reasoningText.text;
                      console.log('[EXTENDED_THINKING] Reasoning content detected (no data prefix):', thinkingText.substring(0, 100));
                      const thinkingEvent: AgentThinkingEvent = {
                        event_type: 'agent_thinking',
                        source: 'supervisor_agent',
                        timestamp: parsed.timestamp || Date.now(),
                        data: {
                          agent: 'supervisor',
                          thinking: thinkingText
                        },
                        metadata: parsed.metadata || { request_id: 'unknown', session_id: 'unknown' }
                      };
                      onAgentThinking(thinkingEvent);
                    }
                  }
                }
              }

              // Extract tool calls from supervisor_message events to track pipeline progress (no data prefix)
              if (parsed.event_type === 'supervisor_message' && parsed.data?.content && onProgress) {
                const content = parsed.data.content;
                if (Array.isArray(content)) {
                  for (const block of content) {
                    if (block.toolUse && block.toolUse.name) {
                      const toolName = block.toolUse.name;
                      console.log('[SUPERVISOR_MESSAGE] Tool call detected (no data prefix):', toolName);

                      // Map tool names to pipeline stages
                      const stageMapping: Record<string, { stage: PipelineProgressEvent['stage'], message: string }> = {
                        'metadata_agent_tool': { stage: 'metadata', message: 'Analyzing metadata and schema' },
                        'query_exec_agent_tool': { stage: 'sql', message: 'Generating and executing SQL query' },
                        'visualization_agent_tool': { stage: 'results', message: 'Creating visualization' }
                      };

                      const stageInfo = stageMapping[toolName];
                      if (stageInfo) {
                        const syntheticProgress: PipelineProgressEvent = {
                          type: 'pipeline_progress',
                          stage: stageInfo.stage,
                          status: 'in_progress',
                          message: stageInfo.message
                        };
                        console.log('[PIPELINE_PROGRESS] Generated from supervisor_message tool call (no data prefix):', syntheticProgress);
                        onProgress(syntheticProgress);
                      }
                    } else if (block.toolResult && block.toolResult.status === 'success') {
                      // Tool completed successfully - try to mark stage as completed
                      console.log('[SUPERVISOR_MESSAGE] Tool result received (no data prefix):', block.toolResult.toolUseId);
                    }
                  }
                }
              }

              if (onSupervisorStream) {
                onSupervisorStream(parsed as SupervisorStreamEvent);
              }
              continue;
            } else if (parsed.type === 'final_response' || parsed.event_type === 'final_response') {
              // Handle nested data structure when event_type is 'final_response'
              const responseData = parsed.event_type === 'final_response' && parsed.data && typeof parsed.data === 'object' && !Array.isArray(parsed.data) && parsed.data.query !== undefined
                ? parsed.data
                : parsed;

              console.log('[FINAL_RESPONSE] Final response event (no data prefix) received:', {
                hasQuery: !!responseData.query,
                hasData: !!responseData.data,
                hasVisualization: !!responseData.visualization,
                hasInsights: !!responseData.insights,
                hasAgentMetrics: !!responseData.agent_metrics_combined,
                isNested: responseData !== parsed,
              });
              const bedrockResponse: BedrockAgentCoreResponse = {
                query: responseData.query,
                data: responseData.data || [],
                agent_metrics_combined: responseData.agent_metrics_combined,
                insights: responseData.insights,
                visualization: responseData.visualization,
              };
              return transformBedrockResponse(bedrockResponse);
            } else if (parsed.query !== undefined && Array.isArray(parsed.data)) {
              // Legacy format (backward compatibility) - must have query string AND data array
              return transformBedrockResponse(parsed);
            }
            
            // Accumulate if not recognized
            accumulatedData += trimmed;
          } catch (e) {
            console.log('JSON parse failed, will try accumulated:', e);
            accumulatedData += trimmed;
          }
        }
      }
    }
    
    // After stream ends, try to parse any remaining data
    if (buffer.trim()) {
      allLines.push(buffer);
      const trimmed = buffer.trim();
      console.log('Processing remaining buffer:', trimmed.substring(0, 200));
      if (trimmed.startsWith('data: ')) {
        accumulatedData += trimmed.substring(6).trim();
      } else if (trimmed.startsWith('{')) {
        accumulatedData += trimmed;
      }
    }
    
    // If no data was received at all, throw a more informative error
    if (!hasReceivedData && allLines.length === 0) {
      const errorMessage = 'SSE stream was empty - no data received from backend. ' +
        'This may indicate: (1) Backend processing error, (2) Authentication/authorization issue, ' +
        '(3) Query processing failure, or (4) Rate limiting. Please check backend logs for details.';
      console.error('Empty SSE stream error:', {
        errorMessage,
        responseStatus: '200 OK',
        contentType: 'text/event-stream',
        hasBody: true,
        bodyLocked: false,
      });
      throw new Error(errorMessage);
    }
    
    // Log all lines for debugging
    console.log('All SSE lines received:', allLines);
    console.log('Accumulated data length:', accumulatedData.length);
    console.log('Accumulated data preview:', accumulatedData.substring(0, 1000));
    
    // Final attempt to parse accumulated data
    if (accumulatedData.trim()) {
      try {
        const parsed = JSON.parse(accumulatedData.trim());
        console.log('Successfully parsed final accumulated SSE data:', {
          type: parsed.type,
          hasQuery: !!parsed.query,
          hasData: !!parsed.data,
          keys: Object.keys(parsed),
        });
        
        // Check the event type (supports both 'type' and 'event_type' keys)
        if (parsed.type === 'final_response' || parsed.event_type === 'final_response') {
          // Handle nested data structure when event_type is 'final_response'
          const responseData = parsed.event_type === 'final_response' && parsed.data && typeof parsed.data === 'object' && !Array.isArray(parsed.data) && parsed.data.query !== undefined
            ? parsed.data
            : parsed;

          const bedrockResponse: BedrockAgentCoreResponse = {
            query: responseData.query,
            data: responseData.data || [],
            visualization: responseData.visualization,
            insights: responseData.insights,
            agent_metrics_combined: responseData.agent_metrics_combined,
          };
          return transformBedrockResponse(bedrockResponse);
        } else if (parsed.query !== undefined && Array.isArray(parsed.data)) {
          // Legacy format (backward compatibility) - must have query string AND data array
          return transformBedrockResponse(parsed);
        }
      } catch (e) {
        console.error('Failed to parse accumulated SSE data:', {
          error: e,
          dataLength: accumulatedData.length,
          dataPreview: accumulatedData.substring(0, 1000),
        });
      }
    }
    
    // Try to find JSON in all lines combined
    const allText = allLines.join('\n');
    console.log('Trying to extract JSON from all text:', allText.substring(0, 1000));
    
    // Try to find JSON object in the text
    const jsonMatch = allText.match(/\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/s);
    if (jsonMatch) {
      try {
        const parsed = JSON.parse(jsonMatch[0]);
        console.log('Extracted and parsed JSON from text:', {
          hasQuery: !!parsed.query,
          hasData: !!parsed.data,
        });
        if (parsed.query !== undefined && Array.isArray(parsed.data)) {
          // Legacy format (backward compatibility) - must have query string AND data array
          return transformBedrockResponse(parsed);
        }
      } catch (e) {
        console.error('Failed to parse extracted JSON:', e);
      }
    }
    
    // Check if we received supervisor streaming messages
    // If so, this is a valid conversational response (may include query/data/visualization from tool results)
    if (hasReceivedSupervisorMessages && supervisorStreamComplete) {
      console.log('Supervisor stream completed successfully', {
        hasQuery: !!toolResultQuery,
        hasData: !!toolResultData,
        hasVisualization: !!toolResultVisualization
      });
      
      // Build response from accumulated tool results
      return {
        success: true,
        data: {
          sqlQuery: toolResultQuery || '',
          tableData: toolResultData || [],
          summary: {},
          visualization: toolResultVisualization ? {
            status: 'success',
            visualization: toolResultVisualization
          } : undefined,
          insights: toolResultVisualization?.insights || []
        },
        metadata: {
          executionTime: 0,
          tokensUsed: 0
        },
        agent_metrics_combined: undefined
      };
    }
    
    throw new Error(`SSE stream completed but no valid JSON response found. Received ${allLines.length} lines, accumulated ${accumulatedData.length} chars. Preview: ${allText.substring(0, 500)}`);
  } finally {
    reader.releaseLock();
  }
}

// Helper function to parse response text that might be in different formats
function parseResponseText(responseText: string): BedrockAgentCoreResponse {
  // Clean the response text
  const cleaned = responseText.trim();
  
  // Try direct JSON parse first
  try {
    return JSON.parse(cleaned);
  } catch (e) {
    // Continue to other parsing methods
  }
  
  // Try handling SSE format ("data: {...}")
  if (cleaned.startsWith('data: ')) {
    try {
      return JSON.parse(cleaned.substring(6).trim());
    } catch (e) {
      // Continue
    }
  }
  
  // Try extracting JSON from lines (SSE format with multiple lines)
  const lines = cleaned.split('\n');
  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed.startsWith('data: ')) {
      try {
        return JSON.parse(trimmed.substring(6).trim());
      } catch (e) {
        continue;
      }
    } else if (trimmed.startsWith('{')) {
      try {
        return JSON.parse(trimmed);
      } catch (e) {
        continue;
      }
    }
  }
  
  // Try to extract JSON object from text using regex
  const jsonMatch = cleaned.match(/\{[\s\S]*\}/);
  if (jsonMatch) {
    try {
      return JSON.parse(jsonMatch[0]);
    } catch (e) {
      // Continue
    }
  }
  
  // If all parsing attempts fail, throw a helpful error
  throw new Error(
    `Failed to parse response as JSON. Response preview: ${cleaned.substring(0, 500)}`
  );
}

// Generate unique session ID (36-character UUID v4 with dashes, uppercase)
// Format: XXXXXXXX-XXXX-4XXX-YXXX-XXXXXXXXXXXX
// Example: 086DE295-1FC3-4450-B461-A38AD7F48461
export function generateSessionId(): string {
  // Use crypto.randomUUID() if available (Node.js 16.7+ / modern browsers)
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID().toUpperCase();
  }
  
  // Fallback: Generate UUID v4 manually
  // Format: XXXXXXXX-XXXX-4XXX-YXXX-XXXXXXXXXXXX
  const hexDigits = '0123456789ABCDEF';
  const generateHex = (length: number): string => {
    let result = '';
    for (let i = 0; i < length; i++) {
      result += hexDigits[Math.floor(Math.random() * 16)];
    }
    return result;
  };
  
  // UUID v4 format with version 4 and variant bits
  const part1 = generateHex(8);
  const part2 = generateHex(4);
  const part3 = '4' + generateHex(3); // Version 4
  const part4 = (8 + Math.floor(Math.random() * 4)).toString(16).toUpperCase() + generateHex(3); // Variant bits (8, 9, A, B)
  const part5 = generateHex(12);
  
  return `${part1}-${part2}-${part3}-${part4}-${part5}`;
}

// Generate unique trace ID (32-character hexadecimal string, lowercase, no dashes)
// Format: 32 hex characters
// Example: 78671233ae2145379557f1e5495b4c3c
export function generateTraceId(): string {
  const hexDigits = '0123456789abcdef';
  let result = '';
  for (let i = 0; i < 32; i++) {
    result += hexDigits[Math.floor(Math.random() * 16)];
  }
  return result;
}

// Pipeline Progress Event Type
export interface PipelineProgressEvent {
  type: "pipeline_progress";
  stage: "router" | "guardrails" | "supervisor" | "metadata" | "sql" | "execution" | "results";
  status: "pending" | "in_progress" | "completed" | "error" | "skipped";
  message: string;
  query?: string;        // Present for "sql" stage when completed
  rows?: number;         // Present for "execution" stage when completed
  error?: string;        // Present when status is "error"
  // Result object from FAQ/Saved Query paths - contains query and data directly
  result?: {
    query?: string;      // SQL query (for sql stage completed - FAQ/Saved Query path)
    data?: any[];        // Query results array (for execution stage completed - FAQ/Saved Query path)
    rows?: number;       // Row count (for execution stage completed)
  };
}

// Agent Thinking Event Type - surfaces agent reasoning to frontend
export interface AgentThinkingEvent {
  event_type: "agent_thinking";
  source: string;
  timestamp: number;
  data: {
    agent: "supervisor" | "metadata" | "sql" | "visualization";
    thinking: string;
    stage?: string;
    tool_name?: string;
    decision?: string;
    inputs?: Record<string, any>;
  };
  metadata: {
    request_id: string;
    session_id: string;
  };
}

// Supervisor streaming event types
export interface SupervisorMessageStartEvent {
  event_type: "supervisor_message_start";
  source: string;
  timestamp: number;
  data: {
    role: string;
    content_block_count: number;
  };
  metadata: {
    request_id: string;
    session_id: string;
  };
}

export interface SupervisorTextDeltaEvent {
  event_type: "supervisor_text_delta";
  source: string;
  timestamp: number;
  data: {
    delta: string;
    content_block_index: number;
    accumulated_length: number;
    batched?: boolean;
    batch_size?: number;
  };
  metadata: {
    request_id: string;
    session_id: string;
  };
}

export interface SupervisorMessageStopEvent {
  event_type: "supervisor_message_stop";
  source: string;
  timestamp: number;
  data: {
    stop_reason: string;
    total_length: number;
  };
  metadata: {
    request_id: string;
    session_id: string;
  };
}

export interface SupervisorMessageEvent {
  event_type: "supervisor_message";
  source: string;
  timestamp: number;
  data: {
    role: string;
    content: Array<{
      text?: string;
      toolUse?: {
        toolUseId: string;
        name: string;
        input: Record<string, any>;
      };
      toolResult?: {
        toolUseId: string;
        status: string;
        content: Array<{ text: string }>;
      };
    }>;
  };
  metadata: {
    request_id: string;
    session_id: string;
  };
}

export interface StreamingEvent {
  event_type: "streaming_event";
  source: string;
  timestamp: number;
  data: {
    type?: string;
    delta?: any;
    current_tool_use?: {
      toolUseId: string;
      name: string;
      input: string;
    };
    event?: {
      contentBlockStart?: {
        start?: {
          toolUse?: {
            toolUseId: string;
            name: string;
            type: string;
          };
        };
        contentBlockIndex?: number;
      };
    };
    event_loop_cycle_id?: string;
  };
  metadata: {
    request_id: string;
    session_id: string;
  };
}

export interface ToolExecutionResultEvent {
  event_type: "tool_execution_result";
  source: "tool";
  tool_name: "query_exec_agent_tool" | "visualization_agent_tool" | "metadata_agent_tool";
  timestamp: number;
  data: {
    execution_id?: string;
    status?: "success" | "error";
    result: {
      query?: string;
      data?: any[];
      data_row_count?: number;
      visualization?: {
        chart_type?: string;
        config?: any;
        kpis?: any[];
        insights?: {
          key_findings?: string[];
          strategic_analysis?: string[];
          recommendations?: any[];
        };
        type?: string;
        title?: string;
        chart_data?: any;
      };
    };
  };
  metadata?: {
    request_id: string;
    session_id: string;
  };
}

// Final Response Stream Event (sent through supervisor stream callback)
export interface FinalResponseStreamEvent {
  event_type: "final_response";
  source: string;
  timestamp: number;
  data: {
    query?: string | null | 'not_called';
    data?: any[] | 'not_called';
    visualization?: any | 'not_called';
    insights?: any | 'not_called';
    message?: string;
    data_total_rows?: number;
    data_truncated?: boolean;
    agent_metrics?: any;
  };
  metadata?: {
    request_id?: string;
    session_id?: string;
    total_duration_ms?: number;
    status?: string;
  };
}

export type SupervisorStreamEvent =
  | SupervisorMessageStartEvent
  | SupervisorTextDeltaEvent
  | SupervisorMessageStopEvent
  | SupervisorMessageEvent
  | StreamingEvent
  | ToolExecutionResultEvent
  | FinalResponseStreamEvent;

// Agent Metrics Combined Type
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

// Final Response Event Type
export interface FinalResponseEvent {
  type: "final_response";
  query: string;
  data: Array<Record<string, any>>;
  visualization?: {
    status: string;
    kpis?: Array<{
      label: string;
      value: string;
      icon: string;
      trend: string | null;
      status?: string;
      subtitle?: string;
    }>;
    data?: {
      columns: string[];
      rows: any[];
    };
    visualization?: {
      type: string;
      title: string;
      chart_data: {
        data?: Array<Record<string, any>>;
        dataKeys?: Array<{
          key: string;
          name: string;
          stroke?: string;
          strokeWidth?: number;
          fill?: string;
        }>;
        xAxisKey?: string;
        xAxisLabel?: string;
        yAxisLabel?: string;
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
      gradients?: Array<{
        id: string;
        type: 'linear' | 'radial';
        x1?: string;
        y1?: string;
        x2?: string;
        y2?: string;
        stops: Array<{
          offset: string;
          stopColor: string;
          stopOpacity: number;
        }>;
      }>;
      referenceLines?: Array<{
        type: 'horizontal' | 'vertical';
        value: number;
        label?: string;
        stroke?: string;
        strokeDasharray?: string;
        strokeWidth?: number;
      }>;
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
        priority?: 'high' | 'medium' | 'low';
        metrics?: {
          impact?: string;
          deviation?: string;
        };
        actions?: string[];
      }>;
    };
    metadata?: {
      row_count?: number;
      column_count?: number;
      columns?: string[];
      chart_reasoning?: string;
      question_id?: string;
      source?: string;
      total_rows?: number;
      visualization_rows?: number;
    };
  };
  agent_metrics_combined?: AgentMetricsCombined;
}

// Progress callback type
export type PipelineProgressCallback = (progress: PipelineProgressEvent) => void;
export type SupervisorStreamCallback = (event: SupervisorStreamEvent) => void;
export type AgentThinkingCallback = (event: AgentThinkingEvent) => void;

// Types for API requests and responses
export interface QueryRequest {
  query: string;
  sessionId?: string;
  onProgress?: PipelineProgressCallback;
  onSupervisorStream?: SupervisorStreamCallback;
  onAgentThinking?: AgentThinkingCallback;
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
        status?: string; // v2: status indicator
        subtitle?: string; // v2: additional subtitle
      }>;
      data?: {
        columns: string[];
        rows: any[];
      };
    visualization?: {
        type: string;
        title: string;
        chart_data: {
          // v2 format
          data?: Array<Record<string, any>>;
          dataKeys?: Array<{
            key: string;
            name: string;
            stroke?: string;
            strokeWidth?: number;
            fill?: string;
          }>;
          xAxisKey?: string;
          xAxisLabel?: string;
          yAxisLabel?: string;
          // Legacy format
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
        // v2: gradients and referenceLines
        gradients?: Array<{
          id: string;
          type: 'linear' | 'radial';
          x1?: string;
          y1?: string;
          x2?: string;
          y2?: string;
          stops: Array<{
            offset: string;
            stopColor: string;
            stopOpacity: number;
          }>;
        }>;
        referenceLines?: Array<{
          type: 'horizontal' | 'vertical';
          value: number;
          label?: string;
          stroke?: string;
          strokeDasharray?: string;
          strokeWidth?: number;
        }>;
        config?: any;
        alternative_views?: Array<{
      type: string;
      description: string;
        }>;
      };
      // v2: chart property (alternative to visualization, same structure)
      chart?: {
        type: string;
        title: string;
        chart_data: {
          data?: Array<Record<string, any>>;
          dataKeys?: Array<{
            key: string;
            name: string;
            stroke?: string;
            strokeWidth?: number;
            fill?: string;
          }>;
          xAxisKey?: string;
          xAxisLabel?: string;
          yAxisLabel?: string;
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
        gradients?: Array<{
          id: string;
          type: 'linear' | 'radial';
          x1?: string;
          y1?: string;
          x2?: string;
          y2?: string;
          stops: Array<{
            offset: string;
            stopColor: string;
            stopOpacity: number;
          }>;
        }>;
        referenceLines?: Array<{
          type: 'horizontal' | 'vertical';
          value: number;
          label?: string;
          stroke?: string;
          strokeDasharray?: string;
          strokeWidth?: number;
        }>;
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
          // v2: enhanced recommendations
          priority?: 'high' | 'medium' | 'low';
          metrics?: {
            impact?: string;
            deviation?: string;
          };
          actions?: string[];
        }>;
      };
      metadata?: {
        row_count?: number;
        column_count?: number;
        columns?: string[];
        chart_reasoning?: string;
        question_id?: string;
        source?: string;
        // v2: additional metadata
        total_rows?: number;
        visualization_rows?: number;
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
    // Message for conversational responses (when no structured data is returned)
    message?: string;
  };
  metadata?: {
    executionTime: number;
    tokensUsed?: number;
    cost?: number;
  };
  agent_metrics_combined?: AgentMetricsCombined;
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
 * POST to Bedrock AgentCore Runtime endpoint with Azure AD bearer token
 * Includes retry logic for backend cold start issues (empty SSE streams)
 */
export async function executeQuery(request: QueryRequest, retryCount: number = 0): Promise<QueryResponse> {
  const sessionId = request.sessionId || generateSessionId();
  
  // Generate unique trace ID for this request (new for each query)
  const traceId = generateTraceId();
  
  // Get active role ID to include in request body
  const activeRole = await getActiveRoleId();
  
  // Payload for user query: question_id is null, question is user input, activeRole in body
  const requestBody = JSON.stringify({
    question_id: null,
    question: request.query,
    ...(activeRole && { activeRole }), // Include activeRole only if it exists
  }, null, 0);
  
    try {
      // Get headers with Azure AD bearer token and Accept header for SSE
      let headers = await getAuthHeaders(true);
      
      // Add Bedrock-specific headers (Session ID, Trace ID, Custom Role, and Custom User ID)
      headers = await addBedrockHeaders(headers, sessionId, traceId);
      
      console.log('Executing user query to Bedrock endpoint:', BEDROCK_AGENTCORE_ENDPOINT);
      console.log('Session ID:', sessionId);
      console.log('Trace ID:', traceId);
      console.log('Active Role:', activeRole || 'None');
      console.log('Request payload:', requestBody);
      console.log('Request headers:', { 
        ...headers, 
        Authorization: headers.Authorization ? `${headers.Authorization.substring(0, 20)}...` : 'Missing',
        'Content-Type': headers['Content-Type'],
        'Accept': headers['Accept'],
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': headers['X-Amzn-Bedrock-AgentCore-Runtime-Session-Id']?.substring(0, 20) + '...',
        'X-Amzn-Trace-Id': headers['X-Amzn-Trace-Id']?.substring(0, 20) + '...',
      });
      
      // Verify token is actually present
      if (!headers.Authorization || !headers.Authorization.startsWith('Bearer ')) {
        console.error('WARNING: Authorization header is missing or invalid!');
        throw new Error('Missing or invalid authorization token. Please log in again.');
      }
      
      const response = await fetch(BEDROCK_AGENTCORE_ENDPOINT, {
      method: 'POST',
        headers,
        body: requestBody,
        signal: AbortSignal.timeout(300000), // 5 minute timeout for SSE streams
    });

      const responseHeaders = Object.fromEntries(response.headers.entries());
      const awsRequestId = responseHeaders['x-amzn-requestid'] || responseHeaders['x-amzn-RequestId'] || 'N/A';
      
      console.log('Response received:', {
        status: response.status,
        statusText: response.statusText,
        ok: response.ok,
        awsRequestId: awsRequestId,
        headers: responseHeaders,
      });

    if (!response.ok) {
        const errorText = await response.text().catch(() => '');
        console.error('Error response details:', {
          status: response.status,
          statusText: response.statusText,
          errorText: errorText.substring(0, 500),
        });
        let errorData: any = {};
        try {
          errorData = JSON.parse(errorText);
        } catch {
          // If not JSON, use the text as error message
        }
        throw new Error(errorData.message || errorText || `HTTP error! status: ${response.status} - ${response.statusText}`);
      }

      // Check if response is Server-Sent Events (SSE) stream
      const contentType = response.headers.get('content-type') || '';
      const isSSE = contentType.includes('text/event-stream');
      
      console.log('Response content-type:', contentType, 'isSSE:', isSSE);
      console.log('Response body check:', {
        bodyExists: !!response.body,
        bodyUsed: response.bodyUsed,
        bodyLocked: response.body?.locked,
        contentLength: response.headers.get('content-length'),
        transferEncoding: response.headers.get('transfer-encoding'),
        awsRequestId: awsRequestId,
        allHeaders: Object.fromEntries(response.headers.entries()),
      });
      
      if (isSSE) {
        console.log('Detected SSE stream response, reading stream...');
        
        // Check if body exists and is not already used
        if (!response.body) {
          console.error('Response body is null for SSE stream - cannot read');
          throw new Error('Response body is null - cannot read SSE stream. This may indicate a backend error.');
        }
        
        if (response.bodyUsed) {
          console.error('Response body has already been read - cannot read SSE stream again');
          throw new Error('Response body already consumed. This should not happen.');
        }
        
        // Clone the response so we can read it as text if SSE fails
        const responseClone = response.clone();
        
        try {
          // Add a small delay to allow stream to initialize (some backends need this)
          await new Promise(resolve => setTimeout(resolve, 100));
          return await readSSEStream(response, request.onProgress, request.onSupervisorStream, request.onAgentThinking);
        } catch (sseError) {
          // If SSE stream fails (empty or invalid), try to read as text to get error message
          const responseHeaders = Object.fromEntries(response.headers.entries());
          const awsRequestId = responseHeaders['x-amzn-requestid'] || responseHeaders['x-amzn-RequestId'] || 'N/A';
          
          console.error('SSE stream reading failed, attempting to read response as text:', {
            error: sseError,
            errorMessage: sseError instanceof Error ? sseError.message : String(sseError),
            contentType,
            status: response.status,
            statusText: response.statusText,
            awsRequestId: awsRequestId,
            requestPayload: requestBody,
            endpoint: BEDROCK_AGENTCORE_ENDPOINT,
            bodyUsed: response.bodyUsed,
            cloneBodyExists: !!responseClone.body,
            cloneBodyUsed: responseClone.bodyUsed,
          });
          
          try {
            const errorText = await responseClone.text();
            console.error('Response body as text (may contain error message):', {
              textLength: errorText.length,
              textPreview: errorText.substring(0, 1000),
            });
            
            if (errorText && errorText.trim()) {
              // Try to parse as JSON error
              try {
                const errorData = JSON.parse(errorText);
                throw new Error(errorData.message || errorData.error || 'Backend returned an error: ' + errorText.substring(0, 200));
              } catch {
                throw new Error(`Backend returned empty SSE stream. Response text: ${errorText.substring(0, 200)}`);
              }
            }
          } catch (textError) {
            console.error('Failed to read response as text:', textError);
            // If text reading also fails, check if it's a different error
            if (textError instanceof Error && sseError instanceof Error && textError.message !== sseError.message) {
              console.error('Different error when reading as text:', textError.message);
            }
          }
          
          // Check if this is an empty SSE stream error and we haven't exceeded retries
          const isEmptyStreamError = sseError instanceof Error && 
            sseError.message.includes('SSE stream was empty');
          
          if (isEmptyStreamError && retryCount < APP_CONFIG.MAX_RETRIES) {
            console.warn(
              `Empty SSE stream detected (possible backend cold start). ` +
              `Retrying in ${APP_CONFIG.RETRY_DELAY}ms... (attempt ${retryCount + 1}/${APP_CONFIG.MAX_RETRIES})`
            );
            
            // Wait before retrying to allow backend to initialize
            await new Promise(resolve => setTimeout(resolve, APP_CONFIG.RETRY_DELAY));
            
            // Retry the query
            return executeQuery(request, retryCount + 1);
    }

          // Provide more helpful error message with AWS Request ID for backend team
          const enhancedError = new Error(
            `SSE stream was empty - no data received from backend. ` +
            `AWS Request ID: ${awsRequestId}. ` +
            `${retryCount >= APP_CONFIG.MAX_RETRIES ? '(Retries exhausted) ' : ''}` +
            `This may indicate: (1) Backend cold start/initialization delay, (2) Backend processing error, ` +
            `(3) Authentication/authorization issue (check token expiration), ` +
            `(4) Query processing failure, or (5) Rate limiting. ` +
            `Status: ${response.status} ${response.statusText}. ` +
            `Please check backend logs for Request ID: ${awsRequestId}`
          );
          throw enhancedError;
        }
      }

      // Parse regular JSON response
      const responseText = await response.text();
      
      if (!responseText || responseText.trim() === '') {
        console.error('Empty response received:', {
          status: response.status,
          statusText: response.statusText,
          headers: Object.fromEntries(response.headers.entries()),
        });
        throw new Error('Received empty response from backend. Please check backend logs and ensure the endpoint is working correctly.');
      }
      
      console.log('Raw response text length:', responseText.length);
      console.log('Raw response text (first 500 chars):', responseText.substring(0, 500));
      
      let bedrockResponse: BedrockAgentCoreResponse;
      try {
        bedrockResponse = parseResponseText(responseText);
      } catch (parseError) {
        console.error('Response parsing error:', {
          error: parseError,
          responseTextLength: responseText.length,
          responseTextPreview: responseText.substring(0, 1000),
          responseStatus: response.status,
        });
        throw new Error(
          `Failed to parse response: ${parseError instanceof Error ? parseError.message : String(parseError)}`
        );
      }
      
      return transformBedrockResponse(bedrockResponse);
  } catch (error) {
    console.error('Error executing query:', error);
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Network error: Unable to connect to backend. Please check your network connection and backend URL.');
      }
    throw error;
  }
}

/**
 * Get pipeline execution status
 * GET /api/query/pipeline/:sessionId
 */
export async function getPipelineStatus(sessionId: string): Promise<PipelineResponse> {
  try {
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/query/pipeline/${sessionId}`, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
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
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/session/metrics/${sessionId}`, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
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
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET',
      headers,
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
/**
 * Save a query to the backend
 * POST /saved-queries?activeRole={role}
 */
export async function saveQuery(questionText: string, sqlQuery: string): Promise<{ success: boolean; id?: string }> {
  try {
    const headers = await getAuthHeaders();
    
    // Get active role name for query parameter
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    const roleName = selectedRole?.name || '';
    
    if (!roleName) {
      throw new Error('Active role is required to save query');
    }
    
    // URL encode the role name for query parameter
    const encodedRole = encodeURIComponent(roleName);
    
    const response = await fetch(`${API_BASE_URL}/saved-queries?activeRole=${encodedRole}`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        question_text: questionText,
        sql_query: sqlQuery
      }),
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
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

// Type for saved query with ID
export interface SavedQuery {
  id: string;
  question_text: string;
  sql_query?: string;
  created_at?: string; // ISO 8601 date string (e.g., "2025-12-25T00:48:54.080848+00:00")
}

// Type for recent query (backend format)
export interface RecentQuery {
  id: string; // Format: "recent_8bed03a0-f8c6-4927-8685-023829cb074c"
  question_text: string;
  created_at?: string; // ISO 8601 date string (e.g., "2026-01-09T22:27:19.672143+00:00")
  business_unit?: string; // e.g., "Credit", "Personal Loans"
}

export interface RecentQueriesResponse {
  queries: RecentQuery[];
  activeRole: string;
  count: number;
}

export interface SaveRecentQueryResponse {
  id: string;
  message: string;
  activeRole: string;
}

/**
 * Delete a saved query
 * DELETE /saved-queries/{id}?activeRole={role}
 */
export async function deleteSavedQuery(queryId: string): Promise<{ success: boolean }> {
  try {
    const headers = await getAuthHeaders();
    
    // Get active role name for query parameter
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    const roleName = selectedRole?.name || '';
    
    if (!roleName) {
      throw new Error('Active role is required to delete query');
    }
    
    // URL encode the role name for query parameter
    const encodedRole = encodeURIComponent(roleName);
    
    // Extract the ID without the "saved_" prefix if present (backend might expect just the UUID)
    // But let's send it as-is first, user can adjust based on their API
    const url = `${API_BASE_URL}/saved-queries/${queryId}?activeRole=${encodedRole}`;
    console.log('Deleting saved query:', { url, queryId, roleName, encodedRole });
    
    const response = await fetch(url, {
      method: 'DELETE',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => 'Unable to read error response');
      console.error('Error deleting saved query:', {
        status: response.status,
        statusText: response.statusText,
        errorBody: errorText,
      });
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    console.log('Successfully deleted saved query:', queryId);
    return { success: true };
  } catch (error) {
    console.error('Error deleting saved query:', error);
    throw error;
  }
}

/**
 * Get saved queries
 * GET /saved-queries?activeRole={role}
 */
export async function getSavedQueries(): Promise<SavedQuery[]> {
  try {
    const headers = await getAuthHeaders();
    
    // Get active role name for query parameter
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    const roleName = selectedRole?.name || '';
    
    if (!roleName) {
      // Return empty array if no role selected
      return [];
    }
    
    // URL encode the role name for query parameter
    const encodedRole = encodeURIComponent(roleName);
    
    const url = `${API_BASE_URL}/saved-queries?activeRole=${encodedRole}`;
    console.log('Fetching saved queries:', { url, roleName, encodedRole });
    
    const response = await fetch(url, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      // Log detailed error information
      const errorText = await response.text().catch(() => 'Unable to read error response');
      console.error('Error fetching saved queries:', {
        status: response.status,
        statusText: response.statusText,
        url,
        errorBody: errorText,
      });
      
      // For 403 Forbidden, return empty array instead of throwing
      // This allows the app to continue working even if the endpoint isn't accessible
      if (response.status === 403) {
        console.warn('403 Forbidden: Saved queries endpoint may not be accessible or user lacks permissions. Returning empty array.');
        return [];
      }
      
      throw new Error(`HTTP error! status: ${response.status} - ${response.statusText}`);
    }

    const data = await response.json();
    console.log('Saved queries response:', data);
    
    // Handle different response formats
    // Expected: [{ id: "...", question_text: "...", sql_query: "..." }, ...] or { queries: [...] }
    let queriesArray: any[] = [];
    
    if (Array.isArray(data)) {
      queriesArray = data;
    } else if (data.queries && Array.isArray(data.queries)) {
      queriesArray = data.queries;
    }
    
    // Map to SavedQuery objects, ensuring we have an ID
    const savedQueries = queriesArray
      .filter((item: any) => item && (item.question_text || item.question))
      .map((item: any, index: number) => ({
        id: item.id || `saved-${index}`, // Use provided ID or generate one
        question_text: item.question_text || item.question || '',
        sql_query: item.sql_query || item.sqlQuery || undefined,
        created_at: item.created_at || undefined,
      }));
    
    // Sort by created_at (newest first) - queries without created_at go to the end
    return savedQueries.sort((a, b) => {
      if (!a.created_at && !b.created_at) return 0;
      if (!a.created_at) return 1; // a goes to end
      if (!b.created_at) return -1; // b goes to end
      // Both have created_at, sort descending (newest first)
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });
  } catch (error) {
    console.error('Error getting saved queries:', error);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Get recent queries from backend
 * GET /recent-queries?activeRole={role}
 */
export async function getRecentQueries(): Promise<RecentQuery[]> {
  try {
    const headers = await getAuthHeaders();
    
    // Get active role name for query parameter
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    const roleName = selectedRole?.name || '';
    
    if (!roleName) {
      // Return empty array if no role selected
      return [];
    }
    
    // URL encode the role name for query parameter
    const encodedRole = encodeURIComponent(roleName);
    
    const url = `${API_BASE_URL}/recent-queries?activeRole=${encodedRole}`;
    console.log('Fetching recent queries:', { url, roleName, encodedRole });
    
    const response = await fetch(url, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => 'Unable to read error response');
      console.error('Error fetching recent queries:', {
        status: response.status,
        statusText: response.statusText,
        url,
        errorBody: errorText,
      });
      // Return empty array on error to allow app to continue
      return [];
    }

    const data: RecentQueriesResponse = await response.json();
    console.log('Recent queries received:', data);
    
    const queries = data.queries || [];
    
    // Sort by created_at (newest first) - queries without created_at go to the end
    return queries.sort((a, b) => {
      if (!a.created_at && !b.created_at) return 0;
      if (!a.created_at) return 1; // a goes to end
      if (!b.created_at) return -1; // b goes to end
      // Both have created_at, sort descending (newest first)
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });
  } catch (error) {
    console.error('Error fetching recent queries:', error);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Save a recent query to backend
 * POST /recent-queries?activeRole={role}
 * Only saves non-FAQ queries (skip FAQ and saved queries)
 */
export async function saveRecentQueryToBackend(questionText: string): Promise<SaveRecentQueryResponse | null> {
  try {
    // Validate questionText
    if (!questionText || questionText.trim() === '') {
      console.warn('Cannot save recent query: question text is empty');
      return null;
    }
    
    const headers = await getAuthHeaders();
    
    // Get active role name for query parameter
    const { getSelectedRole } = await import('./auth');
    const selectedRole = getSelectedRole();
    const roleName = selectedRole?.name || '';
    
    if (!roleName) {
      console.warn('Cannot save recent query: active role is required');
      return null;
    }
    
    // URL encode the role name for query parameter
    const encodedRole = encodeURIComponent(roleName);
    
    const url = `${API_BASE_URL}/recent-queries?activeRole=${encodedRole}`;
    console.log('Saving recent query:', { url, roleName, questionText });
    
    const response = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        question_text: questionText
      }),
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => 'Unable to read error response');
      console.error('Error saving recent query:', {
        status: response.status,
        statusText: response.statusText,
        url,
        errorBody: errorText,
      });
      // Don't throw - this is non-critical, just log the error
      return null;
    }

    const data: SaveRecentQueryResponse = await response.json();
    console.log('Recent query saved:', data);
    return data;
  } catch (error) {
    console.error('Error saving recent query to backend:', error);
    // Don't throw - this is non-critical, just log the error
    return null;
  }
}

/**
 * Create a new session
 * POST /api/session/create
 */
export async function createSession(): Promise<{ sessionId: string }> {
  // Skip session creation if API is not configured - it's optional for FAQ queries
  if (!API_BASE_URL || API_BASE_URL.includes('localhost')) {
    console.warn('Skipping session creation - API not configured, generating local session ID');
    return { sessionId: generateSessionId() };
  }
  
  const url = `${API_BASE_URL}/session/create`;
  console.log('Creating session:', url);
  
  try {
    const headers = await getAuthHeaders();
    const response = await fetch(url, {
      method: 'POST',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    // Session creation is optional - don't throw, just generate a local session ID
    console.warn('Session creation failed (generating local session ID):', error);
    return { sessionId: generateSessionId() };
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
 * Supports both v1 and v2 response formats
 */
interface BedrockAgentCoreResponse {
  query: string | 'not_called';
  data: any[] | 'not_called';
  agent_metrics_combined?: AgentMetricsCombined;
  insights?: {
    key_findings?: string[];
    strategic_analysis?: string[];
    recommendations?: string[];
  } | 'not_called';
  visualization?: {
    query?: string; // Optional query string in visualization wrapper
    status?: string;
    error?: string; // Error message when status is "error"
    raw_response?: string; // Raw response JSON string when parsing fails
    kpis?: Array<{
      label: string;
      value: string;
      icon: string;
      trend: string | null;
      status?: string; // v2: status indicator (e.g., "critical")
      subtitle?: string; // v2: additional subtitle text
    }>;
    data?: {
      columns: string[];
      rows: any[];
    };
    visualization?: {
      type: string;
      title: string;
      chart_data?: {
        // v2 format: data array with dataKeys
        data?: Array<Record<string, any>>;
        dataKeys?: Array<{
          key: string;
          name: string;
          stroke?: string;
          strokeWidth?: number;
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
      // v2: gradients array for chart gradients
      gradients?: Array<{
        id: string;
        type: 'linear' | 'radial';
        x1?: string;
        y1?: string;
        x2?: string;
        y2?: string;
        stops: Array<{
          offset: string;
          stopColor: string;
          stopOpacity: number;
        }>;
      }>;
      // v2: reference lines for charts
      referenceLines?: Array<{
        type: 'horizontal' | 'vertical';
        value: number;
        label?: string;
        stroke?: string;
        strokeDasharray?: string;
        strokeWidth?: number;
      }>;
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
        // v2: enhanced recommendations
        priority?: 'high' | 'medium' | 'low';
        metrics?: {
          impact?: string;
          deviation?: string;
        };
        actions?: string[];
      }>;
    };
    metadata?: {
      row_count?: number;
      column_count?: number;
      columns?: string[];
      chart_reasoning?: string;
      question_id?: string;
      source?: string;
      // v2: additional metadata
      total_rows?: number;
      visualization_rows?: number;
    };
  };
  // Message field containing full response text (added in backend optimization)
  message?: string;
  // Data truncation info (when data array exceeds 1000 rows)
  data_total_rows?: number;
  data_truncated?: boolean;
}

/**
 * Get FAQ queries
 * GET /questions?activeRole=<role>
 * 
 * Returns list of FAQ questions with IDs from DynamoDB filtered by role
 * Endpoint: {API_BASE_URL}/questions?activeRole=<role>
 * 
 * @param activeRole - The Business Unit role name (e.g., "Credit", "Personal Loans")
 *                     Must be provided to filter FAQ questions by role
 */
export async function getFaqQueries(activeRole?: string): Promise<FaqQuestion[]> {
  // Build URL with activeRole query parameter using existing API_BASE_URL
  let url = `${API_BASE_URL}/questions`;
  
  if (activeRole) {
    // URL-encode the role name (handles spaces like "Personal Loans" -> "Personal%20Loans")
    const encodedRole = encodeURIComponent(activeRole);
    url += `?activeRole=${encodedRole}`;
  } else {
    console.warn('getFaqQueries called without activeRole parameter. FAQ questions may not be filtered by role.');
  }
  
  console.log('Fetching FAQ queries from:', url);
  console.log('Active role:', activeRole);
  
  try {
    // Don't include X-Active-Role header for FAQ questions - role is passed as query parameter
    const headers = await getAuthHeaders(false);
    const response = await fetch(url, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('FAQ Questions API error response:', response.status, errorText);
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    console.log('FAQ Questions API response:', data);
    
    // Backend returns: { 
    //   queries: [{ id: "faq_001", question: "..." }, ...],
    //   activeRole: "Personal Loans",
    //   count: 7
    // }
    const queries = data.queries || [];
    const responseCount = data.count;
    const responseRole = data.activeRole;
    
    console.log('Parsed FAQ queries:', {
      queriesCount: queries.length,
      responseCount: responseCount,
      responseRole: responseRole,
      activeRole: activeRole,
    });
    
    // Validate response structure
    if (!Array.isArray(queries)) {
      console.error('Invalid response format: queries is not an array', data);
      return [];
    }
    
    // Ensure we have the correct structure
    const formattedQueries: FaqQuestion[] = queries.map((q: any) => ({
      id: q.id || '',
      question: q.question || ''
    })).filter(q => q.id && q.question); // Filter out any invalid entries
    
    console.log('Formatted FAQ queries:', formattedQueries);
    
    return formattedQueries;
  } catch (error) {
    console.error('Error getting FAQ queries:', error);
    console.error('API_BASE_URL:', API_BASE_URL);
    console.error('Full URL attempted:', url);
    console.error('Active role:', activeRole);
    // Return empty array on error to allow app to continue
    return [];
  }
}

/**
 * Transform Bedrock AgentCore response to QueryResponse format
 * Handles both v1 and v2 nested visualization structures from backend
 */
function transformBedrockResponse(bedrockResponse: BedrockAgentCoreResponse): QueryResponse {
  // Handle "not_called" fallback from backend when tools weren't invoked
  const query = bedrockResponse.query === 'not_called' ? '' : (bedrockResponse.query || '');
  const data = bedrockResponse.data === 'not_called' ? [] : (bedrockResponse.data || []);
  const insightsData = bedrockResponse.insights === 'not_called' ? undefined : bedrockResponse.insights;

  // The backend returns visualization with a nested structure:
  // v2 format: visualization has direct properties (status, kpis, data) and nested visualization
  // v1 format: visualization.visualization contains everything
  let visWrapper: any = undefined;
  if (bedrockResponse.visualization && 
      typeof bedrockResponse.visualization === 'object' && 
      bedrockResponse.visualization !== null) {
    visWrapper = bedrockResponse.visualization;
  }
  
  // If status is "error" but raw_response exists, try to parse it as fallback
  if (visWrapper?.status === 'error' && visWrapper?.raw_response) {
    try {
      console.log('Visualization status is error, attempting to parse raw_response as fallback');
      const parsedRaw = JSON.parse(visWrapper.raw_response);
      // If raw_response contains visualization data, use it
      if (parsedRaw.visualization) {
        console.log('Successfully parsed raw_response, using parsed visualization data');
        // Replace visWrapper with the parsed visualization data and change status to complete
        visWrapper = {
          ...parsedRaw.visualization,
          status: 'complete', // Override error status since we successfully parsed the data
        };
      }
    } catch (parseError) {
      console.error('Failed to parse raw_response as JSON:', parseError);
      // Continue with original visWrapper (will show error state)
    }
  }
  
  // Extract visualization data - handle both v1 and v2 formats
  // v2 format: visualization has direct properties (status, kpis, data) and chart/visualization nested
  // v1 format: visualization.visualization contains everything
  const visData = visWrapper?.visualization || visWrapper;

  // Extract the actual chart visualization (supports multiple paths)
  // Try: visWrapper.chart (v2 format), visWrapper.visualization (v1 format), or visData as fallback
  const chartVisualization = (visWrapper as any)?.chart || visWrapper?.visualization || visData;

  console.log('[API] Extracted chartVisualization:', {
    hasChart: !!(visWrapper as any)?.chart,
    hasVisualization: !!visWrapper?.visualization,
    chartType: chartVisualization?.type,
    hasChartData: !!chartVisualization?.chart_data
  });
  
  return {
      success: true,
      data: {
      sqlQuery: query,
      tableData: data,
        summary: {},
      visualization: visWrapper ? {
        status: visWrapper.status || (visData as any)?.status || 'complete',
        kpis: visWrapper.kpis || (visData as any)?.kpis,
        data: visWrapper.data || (visData as any)?.data,
        // Support both 'visualization' and 'chart' paths for backward compatibility
        // ResultsStack checks: apiData.visualization?.visualization || apiData.visualization?.chart
        visualization: chartVisualization ? {
          type: chartVisualization.type || '',
          title: chartVisualization.title || '',
          chart_data: chartVisualization.chart_data || {
            labels: [],
            datasets: [],
          },
          // v2: include gradients and referenceLines
          gradients: (chartVisualization as any).gradients,
          referenceLines: (chartVisualization as any).referenceLines,
          config: chartVisualization.config,
          alternative_views: chartVisualization.alternative_views,
        } : undefined,
        // Also add chart property for v2 API compatibility
        chart: chartVisualization ? {
          type: chartVisualization.type || '',
          title: chartVisualization.title || '',
          chart_data: chartVisualization.chart_data || {
            labels: [],
            datasets: [],
          },
          gradients: (chartVisualization as any).gradients,
          referenceLines: (chartVisualization as any).referenceLines,
          config: chartVisualization.config,
          alternative_views: chartVisualization.alternative_views,
        } : undefined,
        insights: visWrapper.insights || (visData as any)?.insights,
        metadata: visWrapper.metadata || (visData as any)?.metadata,
      } : undefined,
      // Support both direct insights from response and nested insights from visualization
      // Pass through full insights object (key_findings, strategic_analysis, recommendations)
      insights: insightsData || visWrapper?.insights || (visData as any)?.insights,
      // Message for conversational responses (when no structured data is returned)
      message: bedrockResponse.message,
      },
      metadata: {
        executionTime: 0,
        tokensUsed: 0,
        cost: 0,
      },
      agent_metrics_combined: bedrockResponse.agent_metrics_combined,
    };
}

/**
 * Execute FAQ query by ID using Bedrock AgentCore
 * POST to Bedrock AgentCore Runtime endpoint with Azure AD bearer token
 * Includes retry logic for backend cold start issues (empty SSE streams)
 * @param questionId - The FAQ question ID to execute
 * @param sessionId - Optional session ID to use (if not provided, will generate one)
 * @param retryCount - Internal retry counter for empty SSE stream handling
 */
export async function executeFaqById(questionId: string, sessionId?: string, retryCount: number = 0, onProgress?: PipelineProgressCallback, onSupervisorStream?: SupervisorStreamCallback, onAgentThinking?: AgentThinkingCallback): Promise<QueryResponse> {
  // Use provided sessionId or generate a new one (for backward compatibility)
  const currentSessionId = sessionId || generateSessionId();
  
  // Generate unique trace ID for this request (new for each query)
  const traceId = generateTraceId();
  
  // Get active role ID to include in request body
  const activeRole = await getActiveRoleId();
  
  // Payload for FAQ query: question_id is the FAQ ID, question is null, activeRole in body
  const requestBody = JSON.stringify({
    question_id: questionId,
    question: null,
    ...(activeRole && { activeRole }), // Include activeRole only if it exists
  }, null, 0);
  
  try {
    // Get headers with Azure AD bearer token and Accept header for SSE
    let headers = await getAuthHeaders(true);
    
    // Add Bedrock-specific headers (Session ID, Trace ID, Custom Role, and Custom User ID)
    headers = await addBedrockHeaders(headers, currentSessionId, traceId);
    
    console.log('Executing FAQ query:', questionId);
    console.log('Bedrock endpoint:', BEDROCK_AGENTCORE_ENDPOINT);
    console.log('Session ID:', currentSessionId);
    console.log('Trace ID:', traceId);
    console.log('Active Role:', activeRole || 'None');
    console.log('Request payload:', requestBody);
    console.log('Request headers:', { 
      ...headers, 
      Authorization: headers.Authorization ? `${headers.Authorization.substring(0, 20)}...` : 'Missing',
      'Content-Type': headers['Content-Type'],
      'Accept': headers['Accept'],
      'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': headers['X-Amzn-Bedrock-AgentCore-Runtime-Session-Id']?.substring(0, 20) + '...',
      'X-Amzn-Trace-Id': headers['X-Amzn-Trace-Id']?.substring(0, 20) + '...',
    });
    
    // Verify token is actually present
    if (!headers.Authorization || !headers.Authorization.startsWith('Bearer ')) {
      console.error('WARNING: Authorization header is missing or invalid!');
      throw new Error('Missing or invalid authorization token. Please log in again.');
    }
      
      const response = await fetch(BEDROCK_AGENTCORE_ENDPOINT, {
        method: 'POST',
        headers,
        body: requestBody,
        signal: AbortSignal.timeout(300000), // 5 minute timeout for SSE streams
      });

      console.log('FAQ Response received:', {
        status: response.status,
        statusText: response.statusText,
        ok: response.ok,
        headers: Object.fromEntries(response.headers.entries()),
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => '');
        console.error('Bedrock AgentCore error response:', {
          status: response.status,
          statusText: response.statusText,
          errorText: errorText.substring(0, 500),
        });
        throw new Error(`HTTP error! status: ${response.status} - ${errorText || response.statusText}`);
      }

      // Check if response is Server-Sent Events (SSE) stream
      const contentType = response.headers.get('content-type') || '';
      const isSSE = contentType.includes('text/event-stream');
      
      console.log('Response content-type:', contentType, 'isSSE:', isSSE);
      console.log('Response body check:', {
        bodyExists: !!response.body,
        bodyLocked: response.body?.locked,
        contentLength: response.headers.get('content-length'),
        transferEncoding: response.headers.get('transfer-encoding'),
      });
      
      if (isSSE) {
        console.log('Detected SSE stream response for FAQ, reading stream...');
        
        // Check if body exists before reading
        if (!response.body) {
          console.error('Response body is null for SSE stream - cannot read');
          throw new Error('Response body is null - cannot read SSE stream. This may indicate a backend error.');
        }
        
        // Clone the response so we can read it as text if SSE fails
        const responseClone = response.clone();
        
        try {
          return await readSSEStream(response, onProgress, onSupervisorStream, onAgentThinking);
        } catch (sseError) {
          // If SSE stream fails (empty or invalid), try to read as text to get error message
          const responseHeaders = Object.fromEntries(response.headers.entries());
          const awsRequestId = responseHeaders['x-amzn-requestid'] || responseHeaders['x-amzn-RequestId'] || 'N/A';
          
          console.error('SSE stream reading failed for FAQ, attempting to read response as text:', {
            error: sseError,
            errorMessage: sseError instanceof Error ? sseError.message : String(sseError),
            contentType,
            status: response.status,
            statusText: response.statusText,
            awsRequestId: awsRequestId,
          });
          
          try {
            // Wait a bit longer before reading text, in case stream is still buffering
            await new Promise(resolve => setTimeout(resolve, 500));
            
            const errorText = await responseClone.text();
            console.error('Response body as text (may contain error message):', {
              textLength: errorText.length,
              textPreview: errorText.substring(0, 1000),
              isEmpty: !errorText || errorText.trim().length === 0,
            });
            
            if (errorText && errorText.trim()) {
              // Try to parse as JSON error
              try {
                const errorData = JSON.parse(errorText);
                throw new Error(errorData.message || errorData.error || 'Backend returned an error: ' + errorText.substring(0, 200));
              } catch (parseError) {
                // If not JSON, but has content, show it
                if (errorText.length > 0) {
                  throw new Error(`Backend returned empty SSE stream. Response text: ${errorText.substring(0, 200)}`);
                }
              }
            }
          } catch (textError) {
            console.error('Failed to read response as text:', textError);
            // If text reading also fails, check if it's a different error
            if (textError instanceof Error && sseError instanceof Error && textError.message !== sseError.message) {
              console.error('Different error when reading as text:', textError.message);
            }
          }
          
          // Check if this is an empty SSE stream error and we haven't exceeded retries
          const isEmptyStreamError = sseError instanceof Error && 
            sseError.message.includes('SSE stream was empty');
          
          if (isEmptyStreamError && retryCount < APP_CONFIG.MAX_RETRIES) {
            console.warn(
              `Empty SSE stream detected for FAQ query (possible backend cold start). ` +
              `Retrying in ${APP_CONFIG.RETRY_DELAY}ms... (attempt ${retryCount + 1}/${APP_CONFIG.MAX_RETRIES})`
            );
            
            // Wait before retrying to allow backend to initialize
            await new Promise(resolve => setTimeout(resolve, APP_CONFIG.RETRY_DELAY));
            
            // Retry the FAQ query with same sessionId and onProgress callback
            return executeFaqById(questionId, currentSessionId, retryCount + 1, onProgress);
          }
          
          // Provide more helpful error message with AWS Request ID for backend team
          const enhancedError = new Error(
            `SSE stream was empty - no data received from backend. ` +
            `AWS Request ID: ${awsRequestId}. ` +
            `${retryCount >= APP_CONFIG.MAX_RETRIES ? '(Retries exhausted) ' : ''}` +
            `This may indicate: (1) Backend cold start/initialization delay, (2) Backend processing error, ` +
            `(3) Authentication/authorization issue (check token expiration), ` +
            `(4) Query processing failure, or (5) Rate limiting. ` +
            `Status: ${response.status} ${response.statusText}. ` +
            `Please check backend logs for Request ID: ${awsRequestId}`
          );
          throw enhancedError;
        }
      }

      // Parse regular JSON response
      const responseText = await response.text();
      
      if (!responseText || responseText.trim() === '') {
        console.error('Empty FAQ response received:', {
          status: response.status,
          statusText: response.statusText,
          headers: Object.fromEntries(response.headers.entries()),
        });
        throw new Error('Received empty response from backend. Please check backend logs and ensure the endpoint is working correctly.');
      }
      
      console.log('Raw FAQ response text length:', responseText.length);
      console.log('Raw FAQ response text (first 500 chars):', responseText.substring(0, 500));
      
      let bedrockResponse: BedrockAgentCoreResponse;
      try {
        bedrockResponse = parseResponseText(responseText);
      } catch (parseError) {
        console.error('FAQ Response parsing error:', {
          error: parseError,
          responseTextLength: responseText.length,
          responseTextPreview: responseText.substring(0, 1000),
          responseStatus: response.status,
        });
        throw new Error(
          `Failed to parse response: ${parseError instanceof Error ? parseError.message : String(parseError)}`
        );
      }
      
      console.log('Bedrock AgentCore response received:', bedrockResponse);
      
      return transformBedrockResponse(bedrockResponse);
  } catch (error) {
    console.error('Error executing FAQ query:', error);
    console.error('Full error details:', {
      message: error instanceof Error ? error.message : String(error),
        endpoint: BEDROCK_AGENTCORE_ENDPOINT,
        questionId: questionId,
    });
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Network error: Unable to connect to backend. Please check your network connection and backend URL.');
      }
    throw error;
  }
}


/**
 * Get infrastructure spend data
 * GET /api/infrastructure-spend
 */
export interface InfrastructureSpend {
  total_spend: number;
  previous_period_spend: number;
  trend_percentage: number;
  daily_average: number;
  cost_centers: {
    Compute: {
      amount: number;
      percentage: number;
    };
    Storage: {
      amount: number;
      percentage: number;
    };
    Network: {
      amount: number;
      percentage: number;
    };
  };
  period: {
    start: string; // Date string like "2025-12-01"
    end: string;   // Date string like "2025-12-31"
  };
}

/**
 * Infrastructure spend since inception (for future use)
 * API endpoint not yet implemented
 */
export interface InfrastructureSpendSinceInception {
  total: number;
  avgPerQuery: number;
  memberSince: string;
  totalQueries: number;
  mostExpensiveQuery?: {
    query: string;
    cost: number;
  };
}

export async function getInfrastructureSpend(): Promise<InfrastructureSpend | null> {
  try {
    const headers = await getAuthHeaders();
    const url = `${API_BASE_URL}/infrastructure-spend`;
    console.log('Fetching infrastructure spend from:', url);
    
    const response = await fetch(url, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data: InfrastructureSpend = await response.json();
    console.log('Infrastructure spend API response:', JSON.stringify(data, null, 2));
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
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/system/metrics`, {
      method: 'GET',
      headers,
      signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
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

