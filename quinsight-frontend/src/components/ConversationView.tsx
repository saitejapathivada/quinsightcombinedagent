import { useState, useEffect, useRef } from "react";
import { Sidebar } from "./Sidebar";
import { QueryInput } from "./QueryInput";
import { SessionTracing, type LogEntry } from "./SessionTracing";
import { ExecutionStepper, ExecutionStep } from "./ExecutionStepper";
import { ConversationVisualization } from "./ConversationVisualization";
import { RightRail } from "./RightRail";
import { Card } from "./ui/card";
import { Button } from "./ui/button";
import { Loader2, MessageSquare, User, Bot, Save, ChevronLeft, ChevronRight, PanelLeftClose, PanelRightClose, CheckCircle } from "lucide-react";
import { formatCurrency, formatNumber } from "./utils/formatters";
import { 
  type SessionMetrics,
  type PipelineProgressEvent,
  type SavedQuery,
  type RecentQuery,
} from "../services/api";
import { updateStepsSequentially } from "../utils/pipelineProgress";

const executionSteps: ExecutionStep[] = [
  { id: 'router', label: 'Router', status: 'pending' },
  { id: 'guardrails', label: 'Guardrails', status: 'pending' },
  { id: 'supervisor', label: 'Supervisor', status: 'pending' },
  { id: 'metadata', label: 'Metadata', status: 'pending' },
  { id: 'sql', label: 'SQL', status: 'pending' },
  { id: 'results', label: 'Results', status: 'pending' },
];

export type ConversationMessageType = 'user' | 'assistant-streaming' | 'assistant-pipeline' | 'assistant-query' | 'assistant-data' | 'assistant-visualization' | 'assistant-insights';

export interface ConversationMessage {
  id: string;
  type: ConversationMessageType;
  content: string;
  data?: any; // For storing data, visualization, and insights content
  timestamp: Date;
  isStreaming?: boolean; // For streaming messages that are still being updated
}

export interface ConversationViewProps {
  // State props
  query: string;
  currentQuery: string;
  conversation: ConversationMessage[];
  isProcessingConversation: boolean;
  sessionLogs: LogEntry[];
  conversationSessionKey: number;
  savedQueries: SavedQuery[];
  recentQueries: RecentQuery[];
  faqQueries: Array<{ id: string; question: string }>;
  systemMetrics: any;
  sessionMetrics: SessionMetrics;
  infrastructureSpend: any;
  
  // Handler props
  onQueryChange: (query: string) => void;
  onQuerySubmit: (queryText: string) => void;
  onRetry: () => void;
  onFaqClick: (questionId: string, questionText: string) => void;
  onRecentQueryClick: (recentQuery: RecentQuery) => void;
  onDeleteSavedQuery: (queryId: string) => void;
  onPipelineProgress: (progress: PipelineProgressEvent) => void;
  onSaveConversation?: () => void;
  onClearConversation?: () => void;
}

export function ConversationView({
  query,
  currentQuery,
  conversation,
  isProcessingConversation,
  sessionLogs,
  conversationSessionKey,
  savedQueries,
  recentQueries,
  faqQueries,
  systemMetrics,
  sessionMetrics,
  infrastructureSpend,
  onQueryChange,
  onQuerySubmit,
  onRetry,
  onFaqClick,
  onRecentQueryClick,
  onDeleteSavedQuery,
  onPipelineProgress,
  onSaveConversation,
  onClearConversation,
}: ConversationViewProps) {
  const [isLeftSidebarCollapsed, setIsLeftSidebarCollapsed] = useState(false);
  const [isRightSidebarCollapsed, setIsRightSidebarCollapsed] = useState(false);
  const [conversationSteps, setConversationSteps] = useState<ExecutionStep[]>(executionSteps);
  const conversationEndRef = useRef<HTMLDivElement>(null);

  // Load sidebar collapse states from localStorage
  useEffect(() => {
    const storedLeftCollapsed = localStorage.getItem('quinsight-left-sidebar-collapsed');
    const storedRightCollapsed = localStorage.getItem('quinsight-right-sidebar-collapsed');
    
    if (storedLeftCollapsed) {
      setIsLeftSidebarCollapsed(JSON.parse(storedLeftCollapsed));
    }
    if (storedRightCollapsed) {
      setIsRightSidebarCollapsed(JSON.parse(storedRightCollapsed));
    }
  }, []);

  // Save sidebar collapse states to localStorage
  useEffect(() => {
    localStorage.setItem('quinsight-left-sidebar-collapsed', JSON.stringify(isLeftSidebarCollapsed));
  }, [isLeftSidebarCollapsed]);

  useEffect(() => {
    localStorage.setItem('quinsight-right-sidebar-collapsed', JSON.stringify(isRightSidebarCollapsed));
  }, [isRightSidebarCollapsed]);

  // Update conversation steps when pipeline progress is received
  useEffect(() => {
    // This will be handled by parent component calling onPipelineProgress
    // For now, we'll update steps when needed
  }, [onPipelineProgress]);

  // Auto-scroll to bottom of conversation
  useEffect(() => {
    if (conversationEndRef.current) {
      conversationEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [conversation]);

  const toggleLeftSidebar = () => {
    setIsLeftSidebarCollapsed(prev => !prev);
  };

  const toggleRightSidebar = () => {
    setIsRightSidebarCollapsed(prev => !prev);
  };

  const saveConversation = () => {
    if (onSaveConversation) {
      onSaveConversation();
    }
  };

  const clearConversation = () => {
    if (onClearConversation) {
      onClearConversation();
    }
  };

  const renderConversationMessage = (message: ConversationMessage) => {
    const isUser = message.type === 'user';
    
    return (
      <div key={message.id} className={`flex gap-3 mb-6 ${isUser ? 'justify-end' : 'justify-start'}`}>
        {!isUser && (
          <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center flex-shrink-0">
            <Bot className="w-4 h-4 text-primary-foreground" />
          </div>
        )}
        
        <div className={`max-w-[80%] ${isUser ? 'order-first' : ''}`}>
          <Card className={`p-4 ${isUser ? 'bg-primary text-primary-foreground ml-auto' : 'bg-card'}`}>
            {message.type === 'user' && (
              <div>
                <p>{message.content}</p>
              </div>
            )}

            {message.type === 'assistant-streaming' && (
              <div>
                <div className="prose prose-sm max-w-none">
                  {message.content ? (
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  ) : (
                    <div className="flex items-center gap-2">
                      <Loader2 className="w-4 h-4 animate-spin text-primary" />
                      <span className="text-sm text-muted-foreground">Thinking...</span>
                    </div>
                  )}
                  {message.isStreaming && message.content && (
                    <span className="inline-block w-2 h-4 bg-primary animate-pulse ml-1"></span>
                  )}
                </div>
              </div>
            )}

            {message.type === 'assistant-pipeline' && (
              <div>
                <h4 className="font-medium mb-3 text-primary">⚡ Query Execution Pipeline</h4>
                <ExecutionStepper
                  steps={conversationSteps}
                  isVisible={true}
                  isCompleted={conversationSteps.every(step => step.status === 'completed')}
                  compact={true}
                />
              </div>
            )}
            
            {message.type === 'assistant-query' && (
              <div>
                <h4 className="font-medium mb-2 text-primary">📝 Query</h4>
                <pre className="bg-muted/20 p-3 rounded text-sm overflow-x-auto">
                  <code>{message.data?.sql}</code>
                </pre>
              </div>
            )}
            
            {message.type === 'assistant-data' && (
              <div>
                <h4 className="font-medium mb-2 text-primary">📊 Data</h4>
                <div className="bg-muted/20 p-4 rounded w-full overflow-x-auto">
                  {message.data?.tableData && message.data.tableData.length > 0 ? (
                    <table className="w-full border-collapse">
                      <thead>
                        <tr className="border-b border-muted">
                          {Object.keys(message.data.tableData[0]).map((key) => (
                            <th 
                              key={key} 
                              className="text-left p-2 text-sm font-medium text-muted-foreground"
                            >
                              {key.charAt(0).toUpperCase() + key.slice(1).replace(/([A-Z])/g, ' $1')}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {message.data.tableData.map((row: any, index: number) => (
                          <tr key={index} className="border-b border-muted/50 hover:bg-muted/30">
                            {Object.entries(row).map(([key, value]: [string, any]) => (
                              <td key={key} className="p-2 text-sm">
                                {typeof value === 'number' 
                                  ? (key.toLowerCase().includes('revenue') || 
                                     key.toLowerCase().includes('rpi') || 
                                     key.toLowerCase().includes('margin') || 
                                     key.toLowerCase().includes('cost') ||
                                     key.toLowerCase().includes('price') ||
                                     key.toLowerCase().includes('amount') ||
                                     key.toLowerCase().includes('total'))
                                    ? formatCurrency(value)
                                    : formatNumber(value)
                                  : String(value)
                                }
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  ) : message.data?.convertedData ? (
                    // Fallback to converted format if raw data not available
                    <div className="space-y-2">
                      {message.data.convertedData.map((row: any, index: number) => (
                        <div key={index} className="flex justify-between p-2 bg-muted/30 rounded">
                          <span className="text-sm">{row.metric}</span>
                          <div className="text-right">
                            <span className="font-medium text-sm">{row.value}</span>
                            {row.change && <span className="text-xs text-green-400 ml-2">{row.change}</span>}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center text-muted-foreground text-sm py-4">
                      No data available
                    </div>
                  )}
                </div>
              </div>
            )}
            
            {message.type === 'assistant-visualization' && (
              <div className="w-full">
                <h4 className="font-medium mb-2 text-primary">📈 Visualization</h4>
                <div className="bg-muted/20 p-4 rounded w-full overflow-x-auto">
                  <div className="w-full" style={{ minWidth: '400px' }}>
                    <ConversationVisualization 
                      query={message.data?.query || ''} 
                      data={message.data}
                    />
                  </div>
                  <p className="text-sm mt-2 text-center text-muted-foreground">
                    {message.data?.description}
                  </p>
                </div>
              </div>
            )}
            
            {message.type === 'assistant-insights' && (
              <div>
                <h4 className="font-medium mb-2 text-primary">💡 Insights</h4>
                <ul className="space-y-2">
                  {message.data?.insights?.map((insight: string, index: number) => (
                    <li key={index} className="flex gap-2">
                      <CheckCircle className="w-4 h-4 text-green-400 mt-0.5 flex-shrink-0" />
                      <span className="text-sm">{insight}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
          
          <div className="text-xs text-muted-foreground mt-1 text-right">
            {message.timestamp.toLocaleTimeString()}
          </div>
        </div>
        
        {isUser && (
          <div className="w-8 h-8 bg-muted rounded-full flex items-center justify-center flex-shrink-0">
            <User className="w-4 h-4 text-muted-foreground" />
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="flex flex-1 min-h-0 relative h-full">
      {/* Left Sidebar with Collapse Functionality */}
      <div className={`transition-all duration-300 ease-in-out ${isLeftSidebarCollapsed ? 'w-0' : 'w-80'} flex-shrink-0 h-full`}>
        <div className={`${isLeftSidebarCollapsed ? 'opacity-0 pointer-events-none' : 'opacity-100'} transition-opacity duration-300 h-full`}>
          <Sidebar 
            onFaqClick={onFaqClick} 
            savedQueries={savedQueries}
            faqQueries={faqQueries}
            recentQueries={recentQueries}
            systemMetrics={systemMetrics}
            onRecentQueryClick={onRecentQueryClick}
            onDeleteSavedQuery={onDeleteSavedQuery}
          />
        </div>
      </div>

      {/* Left Sidebar Toggle Button */}
      {isLeftSidebarCollapsed && (
        <div className="fixed left-4 top-1/2 transform -translate-y-1/2 z-50">
          <Button
            variant="outline"
            size="sm"
            onClick={toggleLeftSidebar}
            className="w-10 h-10 p-0 rounded-full bg-card/90 backdrop-blur-sm border-border/50 hover:bg-card shadow-lg"
          >
            <ChevronRight className="w-4 h-4" />
          </Button>
        </div>
      )}
      
      <main className="flex-1 flex flex-col min-h-0 relative z-10 h-full overflow-hidden">
        {/* Conversation Header with Sidebar Controls */}
        <div className="border-b border-border/50 bg-background/98 backdrop-blur-sm p-4 flex-shrink-0">
          <div className="flex items-center justify-between max-w-4xl mx-auto">
            <div className="flex items-center gap-3">
              {!isLeftSidebarCollapsed && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={toggleLeftSidebar}
                  className="p-2"
                >
                  <PanelLeftClose className="w-4 h-4" />
                </Button>
              )}
              <h2 className="text-lg font-medium">Analytics Conversation</h2>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={saveConversation}
                disabled={conversation.length === 0}
                className="gap-2"
              >
                <Save className="w-4 h-4" />
                Save Conversation
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={clearConversation}
                disabled={conversation.length === 0}
              >
                Clear
              </Button>
              {!isRightSidebarCollapsed && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={toggleRightSidebar}
                  className="p-2"
                >
                  <PanelRightClose className="w-4 h-4" />
                </Button>
              )}
            </div>
          </div>
        </div>

        {/* Conversation Messages */}
        <div className="flex-1 overflow-y-auto scroll-thin">
          <div className="max-w-4xl mx-auto p-6">
            {conversation.length === 0 ? (
              <div className="text-center py-24">
                <MessageSquare className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
                <h3 className="text-xl mb-2">Start a Conversation</h3>
                <p className="text-muted-foreground mb-6">Ask questions about your data or click on FAQ items in the sidebar</p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-lg mx-auto">
                  <Card className="p-4 hover:bg-card/80 cursor-pointer transition-colors" onClick={() => onQuerySubmit("Revenue this month")}>
                    <h4 className="text-primary mb-2">Revenue Analysis</h4>
                    <p className="text-sm text-muted-foreground">Get insights on monthly revenue</p>
                  </Card>
                  <Card className="p-4 hover:bg-card/80 cursor-pointer transition-colors" onClick={() => onQuerySubmit("Top 5 publishers by Media Margin$")}>
                    <h4 className="text-primary mb-2">Publisher Performance</h4>
                    <p className="text-sm text-muted-foreground">Analyze top publishers</p>
                  </Card>
                </div>
              </div>
            ) : (
              <div>
                {conversation.map(renderConversationMessage)}
                {isProcessingConversation && (
                  <div className="flex gap-3 mb-6">
                    <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center flex-shrink-0">
                      <Bot className="w-4 h-4 text-primary-foreground" />
                    </div>
                    <Card className="p-4 bg-card">
                      <div className="flex items-center gap-2">
                        <Loader2 className="w-4 h-4 animate-spin text-primary" />
                        <span className="text-sm">Processing your request...</span>
                      </div>
                    </Card>
                  </div>
                )}
                <div ref={conversationEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* Query Input at Bottom */}
        <div className="border-t border-border/50 bg-background/98 backdrop-blur-sm p-4 flex-shrink-0">
          <div className="max-w-4xl mx-auto">
            <QueryInput
              value={query}
              onChange={onQueryChange}
              onSubmit={onQuerySubmit}
              onRetry={onRetry}
              currentQuery=""
              disabled={isProcessingConversation}
            />
          </div>
        </div>
      </main>

      {/* Right Sidebar with Collapse Functionality */}
      <div className={`transition-all duration-300 ease-in-out ${isRightSidebarCollapsed ? 'w-0' : 'w-80'} flex-shrink-0`}>
        <div className={`${isRightSidebarCollapsed ? 'opacity-0 pointer-events-none' : 'opacity-100'} transition-opacity duration-300 bg-sidebar border-l border-sidebar-border flex flex-col h-full relative z-10`}>
          <div className="p-4 border-b border-sidebar-border">
            <SessionTracing
              key={conversationSessionKey}
              isVisible={isProcessingConversation}
              query={currentQuery}
              onLogsComplete={() => {}}
              shouldStop={!isProcessingConversation}
              logs={sessionLogs}
            />
          </div>
          
          <div className="flex-1 overflow-y-auto scroll-thin">
            <RightRail 
              sessionMetrics={sessionMetrics}
              infrastructureSpend={infrastructureSpend}
            />
          </div>
        </div>
      </div>

      {/* Right Sidebar Toggle Button */}
      {isRightSidebarCollapsed && (
        <div className="fixed right-4 top-1/2 transform -translate-y-1/2 z-50">
          <Button
            variant="outline"
            size="sm"
            onClick={toggleRightSidebar}
            className="w-10 h-10 p-0 rounded-full bg-card/90 backdrop-blur-sm border-border/50 hover:bg-card shadow-lg"
          >
            <ChevronLeft className="w-4 h-4" />
          </Button>
        </div>
      )}
    </div>
  );
}

