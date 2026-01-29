import { useState, useEffect, useRef } from "react";
import { Sidebar } from "./Sidebar";
import { QueryInput } from "./QueryInput";
import { SessionTracing, type LogEntry } from "./SessionTracing";
import { ExecutionStepper, ExecutionStep } from "./ExecutionStepper";
import { ThinkingIndicator } from "./ThinkingIndicator";
import { TypewriterText } from "./TypewriterText";
import { ConversationVisualization } from "./ConversationVisualization";
import { RightRail } from "./RightRail";
import { Card } from "./ui/card";
import { Button } from "./ui/button";
// Dialog import removed - using custom modal instead
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "./ui/dropdown-menu";
import { MessageSquare, User, Bot, PanelLeft, PanelLeftOpen, PanelRight, PanelRightOpen, CheckCircle, TrendingUp, TrendingDown, DollarSign, Lightbulb, Target, Copy, Maximize2, Share2, FileSpreadsheet, FileImage, FileText } from "lucide-react";
import { formatCurrency, formatNumber, copyToClipboard, exportToExcel, exportChartToPDF, exportToPDF } from "./utils/formatters";
import {
  type SessionMetrics,
  type PipelineProgressEvent,
  type SavedQuery,
  type RecentQuery,
} from "../services/api";

// SQL formatter function to properly format SQL queries with line breaks and indentation
const formatSqlQuery = (sql: string): string => {
  if (!sql) return '';

  // Keywords that should start on a new line (uppercase for matching)
  const newLineKeywords = [
    'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'JOIN', 'LEFT JOIN', 'RIGHT JOIN',
    'INNER JOIN', 'OUTER JOIN', 'FULL JOIN', 'CROSS JOIN', 'LEFT OUTER JOIN',
    'RIGHT OUTER JOIN', 'FULL OUTER JOIN', 'GROUP BY', 'ORDER BY', 'HAVING',
    'LIMIT', 'OFFSET', 'UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT', 'WITH', 'AS'
  ];

  // Create a working copy and normalize whitespace
  let formatted = sql.replace(/\s+/g, ' ').trim();

  // Sort keywords by length (longest first) to handle compound keywords like "LEFT JOIN" before "JOIN"
  const sortedKeywords = [...newLineKeywords].sort((a, b) => b.length - a.length);

  // Add line breaks before keywords
  sortedKeywords.forEach(keyword => {
    // Match keyword as whole word (case insensitive), but not at the very start
    const regex = new RegExp(`(?<!^)\\s+(${keyword})\\b`, 'gi');
    formatted = formatted.replace(regex, `\n$1`);
  });

  // Add indentation for subqueries and clauses
  const lines = formatted.split('\n');
  const indentedLines: string[] = [];
  let indentLevel = 0;

  lines.forEach((line, index) => {
    const trimmedLine = line.trim();
    const upperLine = trimmedLine.toUpperCase();

    // Decrease indent for closing parenthesis
    if (trimmedLine.startsWith(')')) {
      indentLevel = Math.max(0, indentLevel - 1);
    }

    // Add proper indentation
    const indent = '  '.repeat(indentLevel);

    // Keywords that should be indented (part of a clause)
    const indentedKeywords = ['AND', 'OR'];
    const shouldExtraIndent = indentedKeywords.some(kw => upperLine.startsWith(kw + ' ') || upperLine === kw);

    if (shouldExtraIndent && index > 0) {
      indentedLines.push(indent + '  ' + trimmedLine);
    } else {
      indentedLines.push(indent + trimmedLine);
    }

    // Increase indent for opening parenthesis that suggests subquery
    const openParens = (trimmedLine.match(/\(/g) || []).length;
    const closeParens = (trimmedLine.match(/\)/g) || []).length;
    indentLevel += openParens - closeParens;
    indentLevel = Math.max(0, indentLevel);
  });

  return indentedLines.join('\n');
};

// Execution steps definition moved to parent component (App.tsx)
// This component receives steps via props for pipeline state isolation

export type ConversationMessageType = 'user' | 'assistant-streaming' | 'assistant-pipeline' | 'assistant-query' | 'assistant-data' | 'assistant-visualization' | 'assistant-insights';

export interface ConversationMessage {
  id: string;
  type: ConversationMessageType;
  content: string;
  data?: any; // For storing data, visualization, and insights content
  timestamp: Date;
  isStreaming?: boolean; // For streaming messages that are still being updated
  hasBeenDisplayed?: boolean; // Track if typewriter animation has completed (prevents re-animation on mode switch)
  isQueued?: boolean; // For messages that are queued but not yet being processed (shown faded)
}

export interface ConversationViewProps {
  // State props
  query: string;
  currentQuery: string;
  conversation: ConversationMessage[];
  isProcessingConversation: boolean;
  sessionLogs: LogEntry[];
  thinkingText?: string; // Streaming reasoning text for ThinkingIndicator
  conversationSessionKey: number;
  savedQueries: SavedQuery[];
  recentQueries: RecentQuery[];
  faqQueries: Array<{ id: string; question: string }>;
  systemMetrics: any;
  sessionMetrics: SessionMetrics;
  infrastructureSpend: any;
  steps: ExecutionStep[]; // Pipeline execution steps
  showPipelineProgress: boolean; // Whether to show pipeline progress (true for query flows, false for conversational)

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
  onMessageDisplayed?: (messageId: string) => void; // Called when typewriter animation completes
}

export function ConversationView({
  query,
  currentQuery,
  conversation,
  isProcessingConversation,
  sessionLogs,
  thinkingText,
  conversationSessionKey,
  savedQueries,
  recentQueries,
  faqQueries,
  systemMetrics,
  sessionMetrics,
  infrastructureSpend,
  steps,
  showPipelineProgress,
  onQueryChange,
  onQuerySubmit,
  onRetry,
  onFaqClick,
  onRecentQueryClick,
  onDeleteSavedQuery,
  onSaveConversation: _onSaveConversation,
  onClearConversation,
  onMessageDisplayed,
}: ConversationViewProps) {
  const [isLeftSidebarCollapsed, setIsLeftSidebarCollapsed] = useState(false);
  const [isRightSidebarCollapsed, setIsRightSidebarCollapsed] = useState(false);
  // Use steps prop from parent instead of local state - this ensures pipeline updates are reflected
  const [expandedVisualization, setExpandedVisualization] = useState<{ data: any; query: string } | null>(null);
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

  // Auto-scroll to bottom of conversation when content changes
  useEffect(() => {
    if (conversationEndRef.current) {
      // Use a small timeout to ensure DOM has updated
      const timeoutId = setTimeout(() => {
        conversationEndRef.current?.scrollIntoView({ behavior: 'smooth' });
      }, 100);
      return () => clearTimeout(timeoutId);
    }
  }, [conversation, steps, isProcessingConversation, thinkingText, showPipelineProgress]);

  const toggleLeftSidebar = () => {
    setIsLeftSidebarCollapsed(prev => !prev);
  };

  const toggleRightSidebar = () => {
    setIsRightSidebarCollapsed(prev => !prev);
  };

  const clearConversation = () => {
    if (onClearConversation) {
      onClearConversation();
    }
  };

  const renderConversationMessage = (message: ConversationMessage) => {
    const isUser = message.type === 'user';
    const isQueued = message.isQueued === true;

    return (
      <div className={`flex gap-3 mb-6 ${isUser ? 'justify-end' : 'justify-start'} ${isQueued ? 'transition-opacity duration-300' : ''}`}>
        {!isUser && (
          <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center flex-shrink-0">
            <Bot className="w-4 h-4 text-primary-foreground" />
          </div>
        )}

        <div className={`max-w-[80%] ${isUser ? 'order-first' : ''}`}>
          <Card className={`p-4 ${isUser ? 'bg-primary text-primary-foreground ml-auto' : 'bg-card'} ${isQueued ? 'opacity-50' : ''}`}>
            {message.type === 'user' && (
              <div className="flex items-center gap-2">
                <p className="flex-1">{message.content}</p>
                {isQueued && (
                  <span className="text-xs bg-primary-foreground/20 text-primary-foreground px-2 py-0.5 rounded-full whitespace-nowrap">
                    Queued
                  </span>
                )}
              </div>
            )}

            {message.type === 'assistant-streaming' && (
              <div>
                {/* Show completed message content when done processing */}
                {message.content && (
                  <p className="whitespace-pre-wrap">
                    <TypewriterText
                      text={message.content}
                      speed={8}
                      skipAnimation={message.hasBeenDisplayed}
                      onComplete={() => onMessageDisplayed?.(message.id)}
                    />
                  </p>
                )}
              </div>
            )}

            {message.type === 'assistant-pipeline' && (
              <div>
                <h4 className="font-medium mb-3 text-primary">⚡ Query Execution Pipeline</h4>
                <ExecutionStepper
                  steps={steps}
                  isVisible={true}
                  isCompleted={steps.every(step => step.status === 'completed')}
                  compact={true}
                />
              </div>
            )}
            
            {message.type === 'assistant-query' && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium text-primary">📝 Query</h4>
                  {message.data?.sql && (
                    <button
                      onClick={() => copyToClipboard(message.data?.sql || '')}
                      className="text-muted-foreground hover:text-foreground p-1 rounded hover:bg-muted/50 transition-colors"
                      title="Copy query"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                  )}
                </div>
                {message.data?.sql ? (
                  <pre className="bg-muted/20 p-3 rounded text-sm overflow-x-auto whitespace-pre-wrap">
                    <code>{formatSqlQuery(message.data.sql)}</code>
                  </pre>
                ) : (
                  <div className="bg-muted/20 p-4 rounded text-center text-muted-foreground text-sm">
                    No data available
                  </div>
                )}
              </div>
            )}
            
            {message.type === 'assistant-data' && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium text-primary">📊 Data</h4>
                  {message.data?.tableData && message.data.tableData.length > 0 && (
                    <button
                      onClick={() => {
                        const tableData = message.data?.tableData || [];
                        if (tableData.length === 0) return;
                        // Convert to tab-separated values (TSV) for easy pasting into spreadsheets
                        const headers = Object.keys(tableData[0]);
                        const headerRow = headers.join('\t');
                        const dataRows = tableData.map((row: any) =>
                          headers.map(h => String(row[h] ?? '')).join('\t')
                        ).join('\n');
                        copyToClipboard(`${headerRow}\n${dataRows}`);
                      }}
                      className="text-muted-foreground hover:text-foreground p-1 rounded hover:bg-muted/50 transition-colors"
                      title="Copy data"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                  )}
                </div>

                {/* KPIs Section */}
                {message.data?.kpis && message.data.kpis.length > 0 && (
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                    {message.data.kpis.map((kpi: any, index: number) => (
                      <div key={index} className="bg-muted/30 p-3 rounded-lg border border-muted/50">
                        <div className="flex items-center gap-2 mb-1">
                          {kpi.icon === 'dollar-sign' && <DollarSign className="w-4 h-4 text-primary" />}
                          {kpi.icon === 'trending-up' && <TrendingUp className="w-4 h-4 text-green-400" />}
                          {kpi.icon === 'trending-down' && <TrendingDown className="w-4 h-4 text-red-400" />}
                          {kpi.icon === 'calculator' && <Target className="w-4 h-4 text-blue-400" />}
                          <span className="text-xs text-muted-foreground">{kpi.label}</span>
                        </div>
                        <div className="flex items-baseline gap-2">
                          <span className={`text-lg font-semibold ${kpi.status === 'critical' ? 'text-red-400' : ''}`}>
                            {kpi.value}
                          </span>
                          {kpi.trend && (
                            <span className={`text-xs ${kpi.trend.startsWith('+') ? 'text-green-400' : kpi.trend.startsWith('-') ? 'text-red-400' : 'text-muted-foreground'}`}>
                              {kpi.trend}
                            </span>
                          )}
                        </div>
                        {kpi.subtitle && <span className="text-xs text-muted-foreground">{kpi.subtitle}</span>}
                      </div>
                    ))}
                  </div>
                )}

                {/* Data Summary */}
                <div className="bg-muted/20 p-4 rounded w-full overflow-x-auto">
                  <div className="flex items-center gap-2 mb-3">
                    <span className="text-sm font-medium">Total Records:</span>
                    <span className="text-lg font-semibold text-primary">
                      {message.data?.tableData?.length ? message.data.tableData.length.toLocaleString() : '0'}
                    </span>
                  </div>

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
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium text-primary">📈 Visualization</h4>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setExpandedVisualization({ data: message.data, query: message.data?.query || '' })}
                    className="text-muted-foreground hover:text-foreground p-1 h-7 w-7"
                    title="Expand visualization"
                  >
                    <Maximize2 className="w-4 h-4" />
                  </Button>
                </div>
                <div className="bg-muted/20 p-4 rounded w-full overflow-x-auto">
                  <div
                    data-chart-message-id={message.id}
                    className="w-full"
                    style={{ minWidth: '400px' }}
                  >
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
              <div className="space-y-4">
                <h4 className="font-medium mb-2 text-primary">💡 Insights</h4>

                {/* Key Findings */}
                {message.data?.key_findings && message.data.key_findings.length > 0 && (
                  <div>
                    <h5 className="text-sm font-medium text-muted-foreground mb-2 flex items-center gap-2">
                      <CheckCircle className="w-4 h-4 text-green-400" />
                      Key Findings
                    </h5>
                    <ul className="space-y-2 ml-6">
                      {message.data.key_findings.map((finding: string, index: number) => (
                        <li key={index} className="flex gap-2 text-sm">
                          <span className="text-green-400">•</span>
                          <span>{finding}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Strategic Analysis */}
                {message.data?.strategic_analysis && message.data.strategic_analysis.length > 0 && (
                  <div>
                    <h5 className="text-sm font-medium text-muted-foreground mb-2 flex items-center gap-2">
                      <Lightbulb className="w-4 h-4 text-yellow-400" />
                      Strategic Analysis
                    </h5>
                    <ul className="space-y-2 ml-6">
                      {message.data.strategic_analysis.map((analysis: string, index: number) => (
                        <li key={index} className="flex gap-2 text-sm">
                          <span className="text-yellow-400">•</span>
                          <span>{analysis}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Recommendations */}
                {message.data?.recommendations && message.data.recommendations.length > 0 && (
                  <div>
                    <h5 className="text-sm font-medium text-muted-foreground mb-2 flex items-center gap-2">
                      <Target className="w-4 h-4 text-blue-400" />
                      Recommendations
                    </h5>
                    <ul className="space-y-2 ml-6">
                      {message.data.recommendations.map((rec: string | { text?: string; category?: string; priority?: string }, index: number) => (
                        <li key={index} className="flex gap-2 text-sm">
                          <span className="text-blue-400">•</span>
                          <span>{typeof rec === 'string' ? rec : rec.text || JSON.stringify(rec)}</span>
                          {typeof rec === 'object' && rec.priority === 'high' && (
                            <span className="text-xs bg-red-500/20 text-red-400 px-2 py-0.5 rounded">High Priority</span>
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Fallback for legacy insights array format */}
                {message.data?.insights && Array.isArray(message.data.insights) && !message.data.key_findings && (
                  <ul className="space-y-2">
                    {message.data.insights.map((insight: string, index: number) => (
                      <li key={index} className="flex gap-2">
                        <CheckCircle className="w-4 h-4 text-green-400 mt-0.5 flex-shrink-0" />
                        <span className="text-sm">{insight}</span>
                      </li>
                    ))}
                  </ul>
                )}

                {/* No data available fallback */}
                {(!message.data?.key_findings || message.data.key_findings.length === 0) &&
                 (!message.data?.strategic_analysis || message.data.strategic_analysis.length === 0) &&
                 (!message.data?.recommendations || message.data.recommendations.length === 0) &&
                 (!message.data?.insights || !Array.isArray(message.data.insights) || message.data.insights.length === 0) && (
                  <div className="bg-muted/20 p-4 rounded text-center text-muted-foreground text-sm">
                    No data available
                  </div>
                )}
              </div>
            )}
          </Card>

          {/* Share Card - Separate box after insights for exporting/sharing the entire response */}
          {message.type === 'assistant-insights' && (
            <Card className="p-3 mt-3 bg-card/50">
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">Export this response</span>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="outline" size="sm" className="text-muted-foreground hover:text-foreground">
                      <Share2 className="w-4 h-4 mr-2" />
                      Share
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end" className="bg-card border-border">
                    <DropdownMenuItem
                      onClick={() => {
                        // Find related data message for this insights message
                        const messageIndex = conversation.findIndex(m => m.id === message.id);
                        const relatedDataMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'assistant-data');
                        if (relatedDataMessage?.data?.tableData) {
                          const relatedUserMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'user');
                          exportToExcel(relatedDataMessage.data.tableData, relatedUserMessage?.content || 'data');
                        }
                      }}
                      className="cursor-pointer"
                    >
                      <FileSpreadsheet className="w-4 h-4 mr-2" />
                      Export to Excel
                    </DropdownMenuItem>
                    <DropdownMenuItem
                      onClick={() => {
                        // Find related messages for this insights message
                        const messageIndex = conversation.findIndex(m => m.id === message.id);
                        const relatedUserMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'user');
                        const relatedVizMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'assistant-visualization');

                        // Set chart-container ID on the correct visualization element
                        if (relatedVizMessage) {
                          // Remove any existing chart-container ID
                          const existingContainer = document.getElementById('chart-container');
                          if (existingContainer) {
                            existingContainer.removeAttribute('id');
                          }
                          // Set ID on the correct visualization
                          const chartElement = document.querySelector(`[data-chart-message-id="${relatedVizMessage.id}"]`);
                          if (chartElement) {
                            chartElement.setAttribute('id', 'chart-container');
                          }
                        }

                        const chartTitle = relatedVizMessage?.data?.title || relatedUserMessage?.content || 'chart';
                        exportChartToPDF(relatedUserMessage?.content || 'chart', chartTitle);
                      }}
                      className="cursor-pointer"
                    >
                      <FileImage className="w-4 h-4 mr-2" />
                      Export Chart as PNG
                    </DropdownMenuItem>
                    <DropdownMenuItem
                      onClick={() => {
                        // Find related messages for this insights message
                        const messageIndex = conversation.findIndex(m => m.id === message.id);
                        const relatedDataMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'assistant-data');
                        const relatedQueryMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'assistant-query');
                        const relatedVizMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'assistant-visualization');
                        const relatedUserMessage = conversation.slice(0, messageIndex).reverse().find(m => m.type === 'user');

                        // Set chart-container ID on the correct visualization element
                        if (relatedVizMessage) {
                          // Remove any existing chart-container ID
                          const existingContainer = document.getElementById('chart-container');
                          if (existingContainer) {
                            existingContainer.removeAttribute('id');
                          }
                          // Set ID on the correct visualization
                          const chartElement = document.querySelector(`[data-chart-message-id="${relatedVizMessage.id}"]`);
                          if (chartElement) {
                            chartElement.setAttribute('id', 'chart-container');
                          }
                        }

                        const queryText = relatedUserMessage?.content || 'Query';
                        const sqlQuery = relatedQueryMessage?.data?.sql || '';
                        const tableData = relatedDataMessage?.data?.tableData || [];
                        const visualization = {
                          ...relatedVizMessage?.data,
                          kpis: relatedDataMessage?.data?.kpis || [],
                          insights: {
                            key_findings: message.data?.key_findings || [],
                            strategic_analysis: message.data?.strategic_analysis || [],
                            recommendations: message.data?.recommendations || []
                          }
                        };

                        exportToPDF(queryText, queryText, sqlQuery, tableData, visualization);
                      }}
                      className="cursor-pointer"
                    >
                      <FileText className="w-4 h-4 mr-2" />
                      Export to PDF
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
            </Card>
          )}
          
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
            <PanelLeft className="w-4 h-4" />
          </Button>
        </div>
      )}
      
      <main className="flex-1 flex flex-col min-h-0 relative z-10 h-full overflow-hidden">
        {/* Conversation Header with Sidebar Controls */}
        <div className="border-b border-border/50 bg-background/98 backdrop-blur-sm px-4 py-7 flex-shrink-0">
          <div className="flex items-center justify-between w-full px-2">
            <div className="flex items-center gap-3">
              {!isLeftSidebarCollapsed && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={toggleLeftSidebar}
                  className="p-2"
                >
                  <PanelLeftOpen className="w-4 h-4" />
                </Button>
              )}
              <h2 className="text-lg font-medium">Analytics Conversation</h2>
            </div>
            <div className="flex items-center gap-2">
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
                  <PanelRightOpen className="w-4 h-4" />
                </Button>
              )}
            </div>
          </div>
        </div>

        {/* Conversation Messages */}
        <div className="flex-1 overflow-y-auto scroll-thin">
          <div className="w-full px-6 py-6">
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
                {/* Render conversation with pipeline inserted after last user message */}
                {conversation.map((message, index) => {
                  // Check if this is the last user message in the conversation
                  const isLastUserMessage = message.type === 'user' &&
                    !conversation.slice(index + 1).some(m => m.type === 'user');

                  return (
                    <div key={message.id}>
                      {renderConversationMessage(message)}

                      {/* Insert pipeline right after the last user message */}
                      {isLastUserMessage && showPipelineProgress && (
                        <div className="flex gap-3 mb-6 justify-start">
                          <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center flex-shrink-0">
                            <Bot className="w-4 h-4 text-primary-foreground" />
                          </div>
                          <div className="max-w-[80%] space-y-4">
                            {/* Pipeline Execution Stepper - stays visible after completion */}
                            <ExecutionStepper
                              steps={steps}
                              isVisible={true}
                              isCompleted={steps.every(s => s.status === 'completed' || s.status === 'skipped')}
                              compact={true}
                            />
                            {/* Thinking Indicator moved to bottom of conversation */}
                          </div>
                        </div>
                      )}

                      {/* Thinking Indicator moved to bottom of conversation */}
                    </div>
                  );
                })}

                {/* Thinking Indicator - shows at BOTTOM of conversation while processing */}
                {isProcessingConversation && (
                  <div className="flex gap-3 mb-6 justify-start">
                    <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center flex-shrink-0">
                      <Bot className="w-4 h-4 text-primary-foreground" />
                    </div>
                    <div className="max-w-[80%]">
                      <Card className="p-4 bg-card">
                        <ThinkingIndicator
                          isVisible={true}
                          isProcessing={true}
                          thinkingText={thinkingText}
                        />
                      </Card>
                    </div>
                  </div>
                )}

                <div ref={conversationEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* Query Input at Bottom */}
        <div className="border-t border-border/50 bg-background/98 backdrop-blur-sm p-4 flex-shrink-0">
          <div className="w-full px-2">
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
            <PanelRight className="w-4 h-4" />
          </Button>
        </div>
      )}

      {/* Expanded Visualization Modal */}
      {expandedVisualization && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setExpandedVisualization(null)}
          />
          {/* Modal Content - Sized to fit chart comfortably */}
          <div className="relative z-10 bg-card border border-border rounded-lg shadow-xl overflow-hidden" style={{ width: '80vw', maxWidth: '1200px' }}>
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-border">
              <h2 className="text-lg font-semibold text-primary">📈 Visualization</h2>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setExpandedVisualization(null)}
                className="h-8 w-8 p-0 hover:bg-muted"
              >
                <span className="text-xl">&times;</span>
              </Button>
            </div>
            {/* Body */}
            <div className="p-8 overflow-auto" style={{ maxHeight: '80vh' }}>
              <div className="w-full" style={{ minHeight: '500px' }}>
                <ConversationVisualization
                  query={expandedVisualization.query}
                  data={expandedVisualization.data}
                  height={500}
                />
                {expandedVisualization.data?.description && (
                  <p className="text-sm mt-4 text-center text-muted-foreground">
                    {expandedVisualization.data.description}
                  </p>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

