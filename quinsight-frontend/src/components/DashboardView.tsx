import { useState, useEffect } from "react";
import { Sidebar } from "./Sidebar";
import { QueryInput } from "./QueryInput";
import { SessionTracing, type LogEntry } from "./SessionTracing";
import { ExecutionStepper, ExecutionStep } from "./ExecutionStepper";
import { ResultsStack } from "./ResultsStack";
import { RightRail } from "./RightRail";
import { Card } from "./ui/card";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { CheckCircle, Loader2, ChevronLeft, ChevronRight, PanelLeftClose, PanelRightClose } from "lucide-react";
import { formatCurrency, formatNumber, formatPercentage } from "./utils/formatters";
import { 
  type QueryResponse,
  type SessionMetrics,
  type PipelineProgressEvent,
  type PipelineProgressCallback,
  type SavedQuery,
  type RecentQuery,
} from "../services/api";
import { updateStepsSequentially, getCurrentActiveStage, getCurrentStageName } from "../utils/pipelineProgress";

// TODO: Replace with actual logo image
const logoImage = '/vite.svg'; // Placeholder - replace with your logo

type AppState = 'empty' | 'tracing' | 'running' | 'results';

const executionSteps: ExecutionStep[] = [
  { id: 'router', label: 'Router', status: 'pending' },
  { id: 'guardrails', label: 'Guardrails', status: 'pending' },
  { id: 'supervisor', label: 'Supervisor', status: 'pending' },
  { id: 'metadata', label: 'Metadata', status: 'pending' },
  { id: 'sql', label: 'SQL', status: 'pending' },
  { id: 'results', label: 'Results', status: 'pending' },
];

export interface DashboardViewProps {
  // State props
  appState: AppState;
  query: string;
  currentQuery: string;
  queryResult: QueryResponse | null;
  apiError: string | null;
  sessionLogs: LogEntry[];
  isAnimating: boolean;
  isViewingRecentQuery: boolean;
  sessionKey: number;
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
  onSaveQuery: (queryToSave: string) => void;
  onDeleteSavedQuery: (queryId: string) => void;
  onPipelineProgress: PipelineProgressCallback;
}

export function DashboardView({
  appState,
  query,
  currentQuery,
  queryResult,
  apiError,
  sessionLogs,
  isAnimating,
  isViewingRecentQuery,
  sessionKey,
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
  onSaveQuery,
  onDeleteSavedQuery,
  onPipelineProgress,
}: DashboardViewProps) {
  const [steps, setSteps] = useState<ExecutionStep[]>(executionSteps);
  const [isLeftSidebarCollapsed, setIsLeftSidebarCollapsed] = useState(false);
  const [isRightSidebarCollapsed, setIsRightSidebarCollapsed] = useState(false);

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

  // Handle pipeline progress events
  useEffect(() => {
    const handleProgress = (progress: PipelineProgressEvent) => {
      setSteps(prevSteps => updateStepsSequentially(prevSteps, progress));
      onPipelineProgress(progress);
    };

    // This will be called from parent when pipeline progress is received
    // For now, we'll rely on parent to call onPipelineProgress
  }, [onPipelineProgress]);

  const resetSteps = () => {
    setSteps(executionSteps.map(step => ({ ...step, status: 'pending' })));
  };

  // Reset steps when appState changes to empty
  useEffect(() => {
    if (appState === 'empty') {
      resetSteps();
    }
  }, [appState]);

  const toggleLeftSidebar = () => {
    setIsLeftSidebarCollapsed(prev => !prev);
  };

  const toggleRightSidebar = () => {
    setIsRightSidebarCollapsed(prev => !prev);
  };

  const getCurrentStatus = () => {
    if (appState === 'results') return { text: 'Complete', icon: CheckCircle, color: 'text-green-400' };
    if (appState === 'running') {
      const currentProcessingStage = getCurrentActiveStage(steps);
      const currentStageName = currentProcessingStage ? getCurrentStageName(currentProcessingStage) : null;
      return { 
        text: currentStageName ? `Processing: ${currentStageName}` : 'Processing...', 
        icon: Loader2, 
        color: 'text-primary',
        spinning: true
      };
    }
    if (appState === 'tracing') return { text: 'Understanding query...', icon: Loader2, color: 'text-primary', spinning: true };
    return null;
  };

  const currentStatus = getCurrentStatus();
  const currentProcessingStage = getCurrentActiveStage(steps);
  const currentStageName = currentProcessingStage ? getCurrentStageName(currentProcessingStage) : null;

  const handleLogsComplete = () => {
    // Session tracing logs completed - pipeline updates now come from backend events
  };

  return (
    <div className="flex flex-1 min-h-0 relative">
      <div 
        className="absolute inset-0 pointer-events-none z-0 flex items-center justify-center"
        style={{
          backgroundImage: `url(${logoImage})`,
          backgroundSize: '400px 400px',
          backgroundRepeat: 'no-repeat',
          backgroundPosition: 'center center',
          opacity: appState === 'empty' ? 0.08 : 0.05,
          filter: 'brightness(1.3) contrast(1.2)',
          transition: 'opacity 0.3s ease-in-out'
        }}
      />
      
      <div 
        className="absolute inset-0 pointer-events-none z-0"
        style={{
          backgroundImage: `url(${logoImage})`,
          backgroundSize: '250px 250px',
          backgroundRepeat: 'no-repeat',
          backgroundPosition: '75% 25%',
          opacity: appState === 'results' ? 0.025 : 0,
          filter: 'brightness(1.1) contrast(1.1)',
          transition: 'opacity 0.5s ease-in-out'
        }}
      />
      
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
      
      <main className="flex-1 flex flex-col min-h-0 relative z-10">
        <div className="flex flex-col flex-1 min-h-0">
          <div className="border-b border-border/50 bg-background/98 backdrop-blur-sm relative z-20">
            <div className="max-w-6xl mx-auto p-4">
              {/* Sidebar Controls Row */}
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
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
                </div>
                <div className="flex items-center gap-2">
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

              {currentQuery && (
                <Card className="p-3 mb-3 bg-card/40 border-border/30 backdrop-blur-sm">
                  <div className="flex items-start gap-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-sm text-muted-foreground">Question:</span>
                        {currentStatus && (
                          <Badge variant="secondary" className="gap-1.5">
                            <currentStatus.icon className={`w-3 h-3 ${currentStatus.color} ${currentStatus.spinning ? 'animate-spin' : ''}`} />
                            {currentStatus.text}
                          </Badge>
                        )}
                      </div>
                      <p className="text-foreground">{currentQuery}</p>
                    </div>
                  </div>
                </Card>
              )}

              <QueryInput
                value={query}
                onChange={onQueryChange}
                onSubmit={onQuerySubmit}
                onRetry={onRetry}
                currentQuery={currentQuery}
                disabled={isAnimating}
              />
            </div>
          </div>

          <div className="flex-1 overflow-y-auto relative z-10 scroll-thin">
            <div className="max-w-6xl mx-auto p-6 space-y-6">
              {/* Show pipeline as soon as query starts (tracing state shows all grey) - hide when viewing recent query */}
              <ExecutionStepper
                steps={steps}
                isVisible={(appState === 'tracing' || appState === 'running' || appState === 'results') && !isViewingRecentQuery}
                isCompleted={appState === 'results'}
              />

              {/* Show processing message below pipeline when tracing (before first pipeline event) */}
              {appState === 'tracing' && (
                <div className="flex items-center justify-center py-4 relative z-10">
                  <div className="text-center">
                    <Loader2 className="w-5 h-5 animate-spin text-primary mx-auto mb-2" />
                    <p className="text-sm text-muted-foreground">
                      Processing your question...
                    </p>
                  </div>
                </div>
              )}
              
              {/* Show processing message below pipeline when running (with current stage) */}
              {appState === 'running' && currentStageName && (
                <div className="flex items-center justify-center py-4 relative z-10">
                  <div className="text-center">
                    <Loader2 className="w-5 h-5 animate-spin text-primary mx-auto mb-2" />
                    <p className="text-sm text-muted-foreground">
                      Processing: {currentStageName}
                    </p>
                  </div>
                </div>
              )}

              <div className="relative z-10">
                <ResultsStack
                  isVisible={appState === 'running' || appState === 'results'}
                  query={currentQuery}
                  onSaveQuery={onSaveQuery}
                  apiData={queryResult?.data}
                />
              </div>

              {appState === 'empty' && (
                <div className="text-center py-24 relative z-10">
                  <h2 className="text-2xl mb-2 text-foreground">Welcome to Quinsight</h2>
                  <p className="text-primary text-lg mb-6">Smarter Insights | Better Decisions</p>
                  
                  {/* Show API connection status */}
                  {apiError && (
                    <div className="mb-6 max-w-md mx-auto">
                      <Card className="p-4 bg-yellow-900/20 border-yellow-700/50">
                        <div className="text-yellow-400 text-sm">
                          <strong>Unable to Process Request</strong>
                          <p className="text-yellow-500/80 mt-1 text-xs">
                            {apiError}
                          </p>
                        </div>
                      </Card>
                    </div>
                  )}
                  
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto">
                    {/* Revenue Analysis - Uses FAQ with ID faq_001 */}
                    <Card 
                      className="p-4 hover:bg-card/80 cursor-pointer transition-colors backdrop-blur-sm bg-card/60" 
                      onClick={() => {
                        const faq001 = faqQueries.find(faq => faq.id === 'faq_001');
                        if (faq001) {
                          onFaqClick(faq001.id, faq001.question);
                        } else {
                          // Fallback if FAQ not loaded yet
                          onQuerySubmit("Revenue this month");
                        }
                      }}
                    >
                      <h3 className="text-primary mb-2">Revenue Analysis</h3>
                      <p className="text-sm text-muted-foreground">Analyze monthly revenue performance</p>
                    </Card>
                    {/* Publisher Performance - Uses FAQ with ID faq_008 */}
                    <Card 
                      className="p-4 hover:bg-card/80 cursor-pointer transition-colors backdrop-blur-sm bg-card/60" 
                      onClick={() => {
                        const faq008 = faqQueries.find(faq => faq.id === 'faq_008');
                        if (faq008) {
                          onFaqClick(faq008.id, faq008.question);
                        } else {
                          // Fallback if FAQ not loaded yet
                          onQuerySubmit("Top 5 publishers by Media Margin$");
                        }
                      }}
                    >
                      <h3 className="text-primary mb-2">Publisher Performance</h3>
                      <p className="text-sm text-muted-foreground">Discover top performing publishers</p>
                    </Card>
                    {/* Demographics Impact - Leave as is for now */}
                    <Card className="p-4 hover:bg-card/80 cursor-pointer transition-colors backdrop-blur-sm bg-card/60" onClick={() => onQuerySubmit("How are consumer demographics impacting mm%")}>
                      <h3 className="text-primary mb-2">Demographics Impact</h3>
                      <p className="text-sm text-muted-foreground">Understand demographic effects on margins</p>
                    </Card>
                  </div>
                </div>
              )}

              <div className="mt-8 pt-4 border-t border-border/30 relative z-10">
                <p className="text-center text-xs text-muted-foreground/50">
                  Underlying data as of [DATE] • Last refresh: [TIME]
                </p>
              </div>

              <div className="h-8"></div>
            </div>
          </div>
        </div>
      </main>

      {/* Right Sidebar with Collapse Functionality */}
      <div className={`transition-all duration-300 ease-in-out ${isRightSidebarCollapsed ? 'w-0' : 'w-80'} flex-shrink-0`}>
        <div className={`${isRightSidebarCollapsed ? 'opacity-0 pointer-events-none' : 'opacity-100'} transition-opacity duration-300 bg-sidebar border-l border-sidebar-border flex flex-col h-full relative z-10`}>
          {!isViewingRecentQuery && (
            <div className="p-4 border-b border-sidebar-border">
              <SessionTracing
                key={sessionKey}
                isVisible={appState !== 'empty'}
                query={currentQuery}
                onLogsComplete={handleLogsComplete}
                shouldStop={!isAnimating && appState === 'results'}
                logs={sessionLogs}
              />
            </div>
          )}
          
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

