import { useState, useEffect, useRef } from "react";
import { Header } from "./components/Header";
import { Sidebar } from "./components/Sidebar";
import { QueryInput } from "./components/QueryInput";
import { SessionTracing, type LogEntry } from "./components/SessionTracing";
import { ExecutionStepper, ExecutionStep } from "./components/ExecutionStepper";
import { ResultsStack } from "./components/ResultsStack";
import { RightRail } from "./components/RightRail";
import { ConversationVisualization } from "./components/ConversationVisualization";
import { Login } from "./components/Login";
import { RoleSelection } from "./components/RoleSelection";
import { Card } from "./components/ui/card";
import { Badge } from "./components/ui/badge";
import { Button } from "./components/ui/button";
import { CheckCircle, Loader2, MessageSquare, User, Bot, Save, ChevronLeft, ChevronRight, PanelLeftClose, PanelRightClose } from "lucide-react";
import { 
  initializeMsal, 
  handleRedirectPromise, 
  isAuthenticated as checkAzureAuth, 
  getUserInfo,
  logout as azureLogout,
  login,
  getSelectedRole,
  setSelectedRole,
  clearSelectedRole
} from "./services/auth";
import { type ApplicationRole, getRoleById } from "./config/roles";
import { formatCurrency, formatNumber, formatPercentage } from "./components/utils/formatters";
import { useAppData } from "./hooks/useAppData";
import { 
  executeQuery as apiExecuteQuery, 
  createSession, 
  saveQuery as apiSaveQuery,
  getSavedQueries,
  deleteSavedQuery,
  executeFaqById,
  generateSessionId,
  getRecentQueries,
  saveRecentQueryToBackend,
  type QueryResponse,
  type SessionMetrics,
  type PipelineProgressEvent,
  type PipelineProgressCallback,
  type SavedQuery,
  type RecentQuery,
  type SupervisorStreamEvent,
  type SupervisorTextDeltaEvent,
  type SupervisorMessageEvent,
  type ToolExecutionResultEvent,
} from "./services/api";
import { updateStepsSequentially, getCurrentActiveStage, getCurrentStageName } from "./utils/pipelineProgress";
import { saveSessionMetrics, getSessionMetrics, clearSessionMetrics } from "./utils/sessionMetricsStorage";
import { 
  extractMetricsFromAgentMetrics, 
  createEmptySessionMetrics 
} from "./utils/sessionMetrics";
// import logoImage from 'figma:asset/e8407959466fc3dfc24991fc33f93d75f5149e73.png';
// TODO: Replace with actual logo image
const logoImage = '/vite.svg'; // Placeholder - replace with your logo

type AppState = 'empty' | 'tracing' | 'running' | 'results';
type ViewMode = 'dashboard' | 'conversation';

type ConversationMessageType = 'user' | 'assistant-streaming' | 'assistant-pipeline' | 'assistant-query' | 'assistant-data' | 'assistant-visualization' | 'assistant-insights';

interface ConversationMessage {
  id: string;
  type: ConversationMessageType;
  content: string;
  data?: any; // For storing data, visualization, and insights content
  timestamp: Date;
  isStreaming?: boolean; // For streaming messages that are still being updated
}

const executionSteps: ExecutionStep[] = [
  { id: 'router', label: 'Router', status: 'pending' },
  { id: 'guardrails', label: 'Guardrails', status: 'pending' },
  { id: 'supervisor', label: 'Supervisor', status: 'pending' },
  { id: 'metadata', label: 'Metadata', status: 'pending' },
  { id: 'sql', label: 'SQL', status: 'pending' },
  { id: 'results', label: 'Results', status: 'pending' },
];

// REMOVED: Mock data generation functions
// All data now comes from backend API via services/api.ts
// Backend team should implement the endpoints defined in services/api.ts

// Error handling helper
const handleApiError = (error: any): string => {
  if (error instanceof Error) {
    const errorMessage = error.message;
    
    // Simplify SSE empty stream errors for end users
    if (errorMessage.includes('SSE stream was empty')) {
      // Still log technical details to console for debugging
      console.error('SSE Stream Error (technical details):', errorMessage);
      return 'No data received. Please try again.';
    }
    
    // Simplify network/fetch errors
    if (errorMessage.includes('Failed to fetch') || errorMessage.includes('network')) {
      return 'Unable to connect. Please check your connection and try again.';
    }
    
    return errorMessage;
  }
  if (typeof error === 'string') {
    return error;
  }
  return 'An unexpected error occurred. Please try again.';
};

export default function App() {
  // Authentication state
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isCheckingAuth, setIsCheckingAuth] = useState<boolean>(true);
  const [userInfo, setUserInfo] = useState<{ name?: string; email?: string; username?: string } | null>(null);
  
  // Role selection state
  const [selectedRole, setSelectedRoleState] = useState<ApplicationRole | null>(null);
  const [showRoleSelection, setShowRoleSelection] = useState<boolean>(false);

  const [viewMode, setViewMode] = useState<ViewMode>('dashboard');
  const [appState, setAppState] = useState<AppState>('empty');
  const [query, setQuery] = useState('');
  const [currentQuery, setCurrentQuery] = useState('');
  const [steps, setSteps] = useState<ExecutionStep[]>(executionSteps);
  const [isAnimating, setIsAnimating] = useState(false);
  const [savedQueries, setSavedQueries] = useState<SavedQuery[]>([]);
  const [sessionKey, setSessionKey] = useState(0);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [sessionLogs, setSessionLogs] = useState<LogEntry[]>([]);
  const [_isLoading, setIsLoading] = useState(false);
  // questionsAsked is now tracked in accumulatedSessionMetrics
  const [isViewingRecentQuery, setIsViewingRecentQuery] = useState(false);

  // Initialize Azure AD and check authentication on mount
  useEffect(() => {
    const initializeAuth = async () => {
      try {
        // Initialize MSAL (must be awaited)
        await initializeMsal();
        
        // Load session ID from sessionStorage if it exists (persists across page refreshes)
        const storedSessionId = sessionStorage.getItem('quinsight-session-id');
        if (storedSessionId) {
          setSessionId(storedSessionId);
          console.log('Loaded existing session ID from sessionStorage:', storedSessionId);
        }
        
        // Handle redirect response from Azure AD
        const response = await handleRedirectPromise();
        
        if (response && response.account) {
          // User successfully authenticated
          console.log('Authentication successful:', response.account.username);
          setIsAuthenticated(true);
          const user = getUserInfo();
          setUserInfo(user);
          localStorage.setItem('isAuthenticated', 'true');
          
          // Check if role is already selected
          const storedRole = getSelectedRole();
          if (storedRole) {
            // Fetch full role object from config
            const fullRole = getRoleById(storedRole.id);
            if (fullRole) {
              setSelectedRoleState(fullRole);
              setShowRoleSelection(false);
              
              // Create session ID if it doesn't exist (when role is already selected on page load)
              const existingSessionId = sessionStorage.getItem('quinsight-session-id');
              if (!existingSessionId) {
                try {
                  const sessionResponse = await createSession();
                  const newSessionId = sessionResponse.sessionId;
                  setSessionId(newSessionId);
                  sessionStorage.setItem('quinsight-session-id', newSessionId);
                  console.log('Session ID created after loading stored role:', newSessionId);
                } catch (error) {
                  console.error('Failed to create session after loading stored role, generating local session ID:', error);
                  const newSessionId = generateSessionId();
                  setSessionId(newSessionId);
                  sessionStorage.setItem('quinsight-session-id', newSessionId);
                  console.log('Local session ID generated after loading stored role:', newSessionId);
                }
              } else {
                setSessionId(existingSessionId);
                console.log('Using existing session ID after loading stored role:', existingSessionId);
              }
            } else {
              // Role ID not found, show selection screen
              setShowRoleSelection(true);
            }
          } else {
            // Show role selection screen
            setShowRoleSelection(true);
          }
        } else {
          // Check if user is already authenticated
          const authenticated = checkAzureAuth();
          if (authenticated) {
            console.log('User already authenticated (from cache)');
            setIsAuthenticated(true);
            const user = getUserInfo();
            setUserInfo(user);
            localStorage.setItem('isAuthenticated', 'true');
            
            // Check if role is already selected
            const storedRole = getSelectedRole();
            if (storedRole) {
              // Fetch full role object from config
              const fullRole = getRoleById(storedRole.id);
              if (fullRole) {
                setSelectedRoleState(fullRole);
                setShowRoleSelection(false);
                
                // Create session ID if it doesn't exist (when role is already selected on page load)
                const existingSessionId = sessionStorage.getItem('quinsight-session-id');
                if (!existingSessionId) {
                  try {
                    const sessionResponse = await createSession();
                    const newSessionId = sessionResponse.sessionId;
                    setSessionId(newSessionId);
                    sessionStorage.setItem('quinsight-session-id', newSessionId);
                    console.log('Session ID created after loading stored role (cached auth):', newSessionId);
                  } catch (error) {
                    console.error('Failed to create session after loading stored role, generating local session ID:', error);
                    const newSessionId = generateSessionId();
                    setSessionId(newSessionId);
                    sessionStorage.setItem('quinsight-session-id', newSessionId);
                    console.log('Local session ID generated after loading stored role (cached auth):', newSessionId);
                  }
                } else {
                  setSessionId(existingSessionId);
                  console.log('Using existing session ID after loading stored role (cached auth):', existingSessionId);
                }
              } else {
                // Role ID not found, show selection screen
                setShowRoleSelection(true);
              }
            } else {
              // Show role selection screen
              setShowRoleSelection(true);
            }
          } else {
            console.log('User not authenticated');
            setIsAuthenticated(false);
            setShowRoleSelection(false);
            // Clear session storage items if user is not authenticated
            sessionStorage.removeItem('quinsight-session-id');
            clearSessionMetrics();
          }
        }
      } catch (error) {
        console.error('Authentication initialization error:', error);
        setIsAuthenticated(false);
      } finally {
        setIsCheckingAuth(false);
      }
    };

    initializeAuth();
  }, []);

  // Handle login - redirects to Azure AD
  const handleLogin = async () => {
    try {
      // This will redirect to Azure AD login page
      await login();
    } catch (error) {
      console.error('Login error:', error);
      // Fallback: if Azure AD is not configured, use local auth
      setIsAuthenticated(true);
      localStorage.setItem('isAuthenticated', 'true');
    }
  };

  // Handle role selection
  const handleRoleSelected = async (role: ApplicationRole) => {
    // Save role to session storage
    setSelectedRole(role);
    setSelectedRoleState(role);
    setShowRoleSelection(false);
    console.log('Role selected:', role);
    
    // Create session ID immediately when role is selected
    // Check if session ID already exists, if not create one
    const existingSessionId = sessionStorage.getItem('quinsight-session-id');
    if (!existingSessionId) {
      try {
        const sessionResponse = await createSession();
        const newSessionId = sessionResponse.sessionId;
        setSessionId(newSessionId);
        sessionStorage.setItem('quinsight-session-id', newSessionId);
        console.log('Session ID created after role selection:', newSessionId);
      } catch (error) {
        console.error('Failed to create session after role selection, generating local session ID:', error);
        const newSessionId = generateSessionId();
        setSessionId(newSessionId);
        sessionStorage.setItem('quinsight-session-id', newSessionId);
        console.log('Local session ID generated after role selection:', newSessionId);
      }
    } else {
      // Use existing session ID
      setSessionId(existingSessionId);
      console.log('Using existing session ID after role selection:', existingSessionId);
    }
  };

  // Handle sign out - clears Azure AD session
  const handleSignOut = async () => {
    try {
      // Clear selected role
      clearSelectedRole();
      setSelectedRoleState(null);
      setShowRoleSelection(false);
      
      // Clear session ID from sessionStorage
      sessionStorage.removeItem('quinsight-session-id');
      setSessionId(null);
      
      // Clear recent queries state (backend will handle persistence)
      setRecentQueries([]);
      
      // Clear session metrics
      clearSessionMetrics();
      setAccumulatedSessionMetrics(createEmptySessionMetrics());
      
      await azureLogout();
      // azureLogout will redirect, but clear local state just in case
      setIsAuthenticated(false);
      setUserInfo(null);
      localStorage.removeItem('isAuthenticated');
    } catch (error) {
      console.error('Logout error:', error);
      // Fallback: clear local state
      clearSelectedRole();
      setSelectedRoleState(null);
      setShowRoleSelection(false);
      // Clear session ID from sessionStorage
      sessionStorage.removeItem('quinsight-session-id');
      setSessionId(null);
      
      // Clear recent queries state (backend will handle persistence)
      setRecentQueries([]);
      
      // Clear session metrics
      clearSessionMetrics();
      setAccumulatedSessionMetrics(createEmptySessionMetrics());
      
      setIsAuthenticated(false);
      setUserInfo(null);
      localStorage.removeItem('isAuthenticated');
    }
  };
  
  // Query result data from API
  const [queryResult, setQueryResult] = useState<QueryResponse | null>(null);
  
  // Recent queries state (fetched from backend via useAppData hook)
  const [recentQueries, setRecentQueries] = useState<RecentQuery[]>([]);
  
  // Local accumulated session metrics (from agent_metrics_combined in query responses)
  // Initialize from sessionStorage if available, otherwise start with empty metrics
  const [accumulatedSessionMetrics, setAccumulatedSessionMetrics] = useState<SessionMetrics>(() => {
    const stored = getSessionMetrics();
    return stored || createEmptySessionMetrics();
  });
  
  // Use custom hook for data fetching (only fetches when authenticated)
  const {
    faqQueries,
    savedQueries: appDataSavedQueries,
    recentQueries: appDataRecentQueries,
    infrastructureSpend,
    systemMetrics,
    isLoading: _isAppDataLoading, // Available for future use (e.g., loading indicators)
    error: appDataError,
  } = useAppData({
    isAuthenticated,
    isCheckingAuth,
    activeRole: selectedRole?.name, // Pass the role name (e.g., "Personal Loans", "Credit")
  });
  
  // Sync recent queries from hook when they update
  useEffect(() => {
    setRecentQueries(appDataRecentQueries);
  }, [appDataRecentQueries]);
  
  // Save metrics to sessionStorage whenever they change
  useEffect(() => {
    saveSessionMetrics(accumulatedSessionMetrics);
  }, [accumulatedSessionMetrics]);
  
  // Use metrics for display (backend provides cumulative totals in agent_metrics_combined)
  const sessionMetrics = accumulatedSessionMetrics;
  
  // Merge saved queries from hook with local state if needed
  useEffect(() => {
    if (appDataSavedQueries.length > 0) {
      setSavedQueries(appDataSavedQueries);
    }
  }, [appDataSavedQueries]);
  
  // Display error message if API error occurs
  useEffect(() => {
    if (apiError) {
      console.error('API Error:', apiError);
    }
  }, [apiError]);

  // Display error from app data fetching if any
  useEffect(() => {
    if (appDataError) {
      console.error('App Data Error:', appDataError);
    }
  }, [appDataError]);
  
  // Sidebar collapse state
  const [isLeftSidebarCollapsed, setIsLeftSidebarCollapsed] = useState(false);
  const [isRightSidebarCollapsed, setIsRightSidebarCollapsed] = useState(false);
  
  // Conversation mode state
  const [conversation, setConversation] = useState<ConversationMessage[]>([]);
  const [isProcessingConversation, setIsProcessingConversation] = useState(false);
  const [conversationSteps, setConversationSteps] = useState<ExecutionStep[]>(executionSteps);
  const [conversationSessionKey, setConversationSessionKey] = useState(0);
  const [savedConversations, setSavedConversations] = useState<{id: string, title: string, messages: ConversationMessage[], timestamp: Date}[]>([]);
  
  // Use refs for streaming to avoid closure issues
  const streamingMessageIdRef = useRef<string | null>(null);
  const accumulatedStreamTextRef = useRef<string>('');
  
  // Use refs to track intervals for proper cleanup
  const stepIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const stepTimeoutRefs = useRef<Set<NodeJS.Timeout>>(new Set());
  const conversationStepIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const conversationStepTimeoutRefs = useRef<Set<NodeJS.Timeout>>(new Set());
  const conversationEndRef = useRef<HTMLDivElement>(null);

  // Load saved data from localStorage on mount
  useEffect(() => {
    // Saved queries are now loaded from backend API via useAppData hook
    // No longer using localStorage for saved queries

    const storedConversations = localStorage.getItem('quinsight-saved-conversations');
    if (storedConversations) {
      try {
        const conversations = JSON.parse(storedConversations);
        setSavedConversations(conversations.map((conv: any) => ({
          ...conv,
          timestamp: new Date(conv.timestamp),
          messages: conv.messages.map((msg: any) => ({
            ...msg,
            timestamp: new Date(msg.timestamp)
          }))
        })));
      } catch (error) {
        console.error('Error loading saved conversations:', error);
      }
    }

    // Load sidebar collapse states
    const storedLeftCollapsed = localStorage.getItem('quinsight-left-sidebar-collapsed');
    const storedRightCollapsed = localStorage.getItem('quinsight-right-sidebar-collapsed');
    
    if (storedLeftCollapsed) {
      setIsLeftSidebarCollapsed(JSON.parse(storedLeftCollapsed));
    }
    if (storedRightCollapsed) {
      setIsRightSidebarCollapsed(JSON.parse(storedRightCollapsed));
    }
  }, []);

  // Save data to localStorage whenever it changes
  // Saved queries are now stored in backend, no longer using localStorage
  // Removed: localStorage save for savedQueries

  useEffect(() => {
    localStorage.setItem('quinsight-saved-conversations', JSON.stringify(savedConversations));
  }, [savedConversations]);

  // Save sidebar collapse states to localStorage
  useEffect(() => {
    localStorage.setItem('quinsight-left-sidebar-collapsed', JSON.stringify(isLeftSidebarCollapsed));
  }, [isLeftSidebarCollapsed]);

  useEffect(() => {
    localStorage.setItem('quinsight-right-sidebar-collapsed', JSON.stringify(isRightSidebarCollapsed));
  }, [isRightSidebarCollapsed]);

  // Auto-scroll to bottom of conversation
  useEffect(() => {
    if (viewMode === 'conversation' && conversationEndRef.current) {
      conversationEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [conversation, viewMode]);

  const clearAllTimers = () => {
    if (stepIntervalRef.current) {
      clearInterval(stepIntervalRef.current);
      stepIntervalRef.current = null;
    }
    
    stepTimeoutRefs.current.forEach(timeout => clearTimeout(timeout));
    stepTimeoutRefs.current.clear();
    
    setIsAnimating(false);
  };

  const clearConversationTimers = () => {
    if (conversationStepIntervalRef.current) {
      clearInterval(conversationStepIntervalRef.current);
      conversationStepIntervalRef.current = null;
    }
    
    conversationStepTimeoutRefs.current.forEach(timeout => clearTimeout(timeout));
    conversationStepTimeoutRefs.current.clear();
  };

  const resetSteps = () => {
    setSteps(executionSteps.map(step => ({ ...step, status: 'pending' })));
  };

  const resetConversationSteps = () => {
    setConversationSteps(executionSteps.map(step => ({ ...step, status: 'pending' })));
  };

  const resetDashboard = () => {
    setViewMode('dashboard');
    setAppState('empty');
    setIsViewingRecentQuery(false); // Reset flag
    setQueryResult(null);
    setQuery('');
    setCurrentQuery('');
    resetSteps();
    setApiError(null);
    setSessionLogs([]); // Clear session logs
  };

  // Handle pipeline progress events from backend
  const handlePipelineProgress: PipelineProgressCallback = (progress: PipelineProgressEvent) => {
    console.log('Pipeline progress received:', progress);
    
    // Update steps sequentially (forward-only progression)
    setSteps(prevSteps => {
      const updated = updateStepsSequentially(prevSteps, progress);
      console.log('Updated steps:', updated.map((s: ExecutionStep) => `${s.id}:${s.status}`).join(', '));
      return updated;
    });
    
    // Also update conversation steps if in conversation mode
    if (viewMode === 'conversation') {
      setConversationSteps(prevSteps => updateStepsSequentially(prevSteps, progress));
    }
    
    // Update session logs with pipeline progress message (for AI Assistant Session panel)
    setSessionLogs(prevLogs => {
      // Map pipeline stage to a log entry ID
      const logId = `log_${progress.stage}`;
      const existingLogIndex = prevLogs.findIndex(log => log.id === logId);
      const existingLog = existingLogIndex >= 0 ? prevLogs[existingLogIndex] : null;
      
      // Map backend status to log status
      let logStatus: 'running' | 'completed' | 'pending' = 'pending';
      if (progress.status === 'in_progress') {
        logStatus = 'running';
      } else if (progress.status === 'completed' || progress.status === 'skipped') {
        logStatus = 'completed';
      } else if (progress.status === 'error') {
        logStatus = 'completed'; // Treat errors as completed for display
      }
      
      const now = new Date();
      let duration: number | undefined;
      let logTimestamp = now;
      
      if (existingLog) {
        // Update existing log - preserve original timestamp for duration calculation
        logTimestamp = existingLog.timestamp;
        
        // Calculate duration if this log is being completed
        if (logStatus === 'completed') {
          const calculatedDuration = (now.getTime() - logTimestamp.getTime()) / 1000; // Duration in seconds
          // Ensure duration is positive and at least 1ms
          duration = calculatedDuration > 0 ? calculatedDuration : 0.001;
        }
      } else if (logStatus === 'completed') {
        // New log created directly as "completed" (no "in_progress" event)
        // Calculate duration from the most recent log's timestamp
        if (prevLogs.length > 0) {
          // Find the most recent log (could be completed or running)
          const mostRecentLog = prevLogs[prevLogs.length - 1];
          const timeSincePrevious = (now.getTime() - mostRecentLog.timestamp.getTime()) / 1000;
          // Use time since previous log as duration
          // If it's very small (<= 0), use minimal duration to show it happened
          duration = timeSincePrevious > 0 ? timeSincePrevious : 0.001; // At least 1ms
        } else {
          // First log - can't calculate from previous, but still show minimal duration
          duration = 0.001; // 1ms minimum to indicate it completed
        }
      }
      // For new logs with "running" status, use current timestamp (will be start time when it completes)
      
      // Final safeguard: ensure completed logs always have a valid duration
      if (logStatus === 'completed' && (!duration || duration <= 0)) {
        // This should rarely happen, but ensures we always have a duration
        duration = 0.001; // 1ms minimum fallback
      }
      
      const newLog: LogEntry = {
        id: logId,
        message: progress.message, // Use the message from backend
        status: logStatus,
        timestamp: logTimestamp, // Preserve original timestamp for duration calculation
        duration: logStatus === 'completed' ? duration : undefined // Only set duration for completed logs
      };
      
      if (existingLogIndex >= 0) {
        // Update existing log
        const updated = [...prevLogs];
        updated[existingLogIndex] = newLog;
        return updated;
      } else {
        // Add new log (maintain order by stage)
        const stageOrder = ['router', 'guardrails', 'metadata', 'sql', 'execution', 'results'];
        const newLogStageIndex = stageOrder.indexOf(progress.stage);
        const insertIndex = prevLogs.findIndex(log => {
          const logStage = log.id.replace('log_', '');
          const logStageIndex = stageOrder.indexOf(logStage);
          return logStageIndex > newLogStageIndex;
        });
        
        if (insertIndex >= 0) {
          const updated = [...prevLogs];
          updated.splice(insertIndex, 0, newLog);
          return updated;
        } else {
          // Append at the end
          return [...prevLogs, newLog];
        }
      }
    });
    
    // Update app state to 'running' when we receive progress updates
    if (appState === 'tracing' || appState === 'empty') {
      setAppState('running');
    }
  };
  
  // Get current processing stage for display
  const currentProcessingStage = getCurrentActiveStage(steps);
  const currentStageName = currentProcessingStage ? getCurrentStageName(currentProcessingStage) : null;

  // Toggle sidebar functions
  const toggleLeftSidebar = () => {
    setIsLeftSidebarCollapsed(prev => !prev);
  };

  const toggleRightSidebar = () => {
    setIsRightSidebarCollapsed(prev => !prev);
  };

  // Convert chart data to Recharts format (array of objects)
  // Handles both new format (data array) and old format (labels + datasets)
  const convertChartDataToRechartsFormat = (chartData: any, chartType?: string): any[] => {
    if (!chartData) {
      return [];
    }

    // NEW FORMAT: If chart_data has 'data' array (Bedrock AgentCore format)
    // The data is already in Recharts format, just return it
    if (chartData.data && Array.isArray(chartData.data)) {
      console.log('Using new chart_data format (data array)');
      return chartData.data;
    }

    // OLD FORMAT: Chart.js format (labels + datasets)
    if (!chartData.labels || !chartData.datasets) {
      return [];
    }

    const { labels, datasets } = chartData;
    
    if (!Array.isArray(labels) || !Array.isArray(datasets) || datasets.length === 0) {
      return [];
    }
    
    // Format date labels (e.g., "2025-06-02 00:00:00" -> "Jun 02" or "week_start2025-06-02 00:00:00" -> "Jun 02")
    const formatDateLabel = (dateString: string) => {
      try {
        // Handle "week_start" prefix
        let cleanDateString = dateString;
        if (dateString.startsWith('week_start')) {
          cleanDateString = dateString.replace('week_start', '');
        }
        const date = new Date(cleanDateString);
        if (isNaN(date.getTime())) {
          return dateString;
        }
        const month = date.toLocaleDateString('en-US', { month: 'short' });
        const day = date.getDate();
        return `${month} ${day}`;
      } catch {
        return dateString;
      }
    };

    // Check if labels look like dates (for timeseries/line charts)
    const isDateLabel = (label: string) => {
      return /^\d{4}-\d{2}-\d{2}/.test(label) || label.startsWith('week_start');
    };

    // Auto-detect chart type if not provided or if labels are dates
    const detectedType = chartType || (labels.length > 0 && isDateLabel(labels[0]) ? 'line_chart' : 'default_bar');

    // For line charts, area charts, or timeseries - combine all datasets
    if (detectedType === 'line_chart' || detectedType === 'area_chart' || detectedType === 'timeseries' || detectedType === 'revenue_timeseries' || isDateLabel(labels[0])) {
      const result: any[] = [];
      labels.forEach((label: string, index: number) => {
        const dataPoint: any = {
          name: formatDateLabel(label),
          label: formatDateLabel(label)
        };
        datasets.forEach((dataset: any) => {
          if (dataset && dataset.data && dataset.data[index] !== undefined) {
            // Use dataset label if available, otherwise use 'value' or dataset index
            // Make sure the key is a valid identifier (no spaces, special chars)
            const rawLabel = dataset.label || (datasets.length === 1 ? 'value' : `dataset_${datasets.indexOf(dataset)}`);
            const key = rawLabel.replace(/\s+/g, '_'); // Replace spaces with underscores
            dataPoint[key] = dataset.data[index];
          }
        });
        result.push(dataPoint);
      });
      console.log('Converted line chart data:', result);
      return result;
    }

    // For bar charts - use first dataset
    if (detectedType === 'bar' || detectedType === 'default_bar' || detectedType === 'client_bar') {
      const dataset = datasets[0];
      if (!dataset || !dataset.data) return [];
      
      return labels.map((label: string, index: number) => ({
        name: label,
        value: dataset.data[index] || 0
      }));
    }

    // For pie/donut charts
    if (detectedType === 'pie' || detectedType === 'donut' || detectedType === 'publisher_donut') {
      const dataset = datasets[0];
      if (!dataset || !dataset.data) return [];
      
      return labels.map((label: string, index: number) => ({
        name: label,
        value: dataset.data[index] || 0
      }));
    }

    // For combo charts (inquiries_revenue_rpi_combo) - combine multiple datasets
    if (detectedType === 'inquiries_revenue_rpi_combo') {
      const result: any[] = [];
      labels.forEach((label: string, index: number) => {
        const dataPoint: any = {
          month: label,
          name: label
        };
        datasets.forEach((dataset: any) => {
          if (dataset && dataset.data && dataset.data[index] !== undefined) {
            dataPoint[dataset.label || 'value'] = dataset.data[index];
          }
        });
        result.push(dataPoint);
      });
      return result;
    }

    // Default: combine all datasets
    const result: any[] = [];
    labels.forEach((label: string, index: number) => {
      const dataPoint: any = { name: label };
      datasets.forEach((dataset: any) => {
        if (dataset && dataset.data && dataset.data[index] !== undefined) {
          dataPoint[dataset.label || 'value'] = dataset.data[index];
        }
      });
      result.push(dataPoint);
    });
    return result;
  };

  // Convert API response data to conversation format
  const convertApiDataToConversationFormat = (apiData: QueryResponse['data']) => {
    if (!apiData || !apiData.tableData || !Array.isArray(apiData.tableData)) {
      return [];
    }
    
    return apiData.tableData.map((row: any) => {
      // Handle different data structures from API
      if (row.metric && row.value) {
        return { metric: row.metric, value: row.value, change: row.change || '' };
      } else if (row.week && row.revenue) {
        return { metric: row.week, value: formatCurrency(row.revenue), change: row.loans ? `${formatNumber(row.loans)} loans` : '' };
      } else if (row.month && row.revenue) {
        return { metric: row.month, value: formatCurrency(row.revenue), change: row.loans ? `${formatNumber(row.loans)} loans` : (row.inquiries ? `${formatNumber(row.inquiries)} inquiries` : '') };
      } else if (row.client && row.revenue) {
        return { metric: row.client, value: formatCurrency(row.revenue), change: row.loans ? `${formatNumber(row.loans)} loans` : '' };
      } else if (row.publisher && row.mediaMargin) {
        return { metric: row.publisher, value: formatCurrency(row.mediaMargin), change: row.leads ? `${formatNumber(row.leads)} leads` : '' };
      } else if (row.demographic && row.mediaMargin) {
        return { metric: row.demographic, value: formatPercentage(row.mediaMargin / 100), change: row.volume ? `${formatNumber(row.volume)} volume` : '' };
      } else if (row.actual && row.target) {
        return { 
          metric: row.metric, 
          value: row.unit === 'currency' ? formatCurrency(row.actual) : formatNumber(row.actual),
          change: `${formatPercentage(row.performance / 100)} vs target`
        };
      } else {
        // Default handling for any other structure
        const keys = Object.keys(row);
        if (keys.length > 0) {
          const firstKey = keys[0];
        const firstValue = Object.values(row)[0];
        return { metric: firstKey, value: String(firstValue), change: '' };
        }
        return { metric: 'Unknown', value: '', change: '' };
      }
    });
  };

  const addConversationMessage = (type: ConversationMessageType, content: string, data?: any) => {
    const message: ConversationMessage = {
      id: `msg-${Date.now()}-${Math.random()}`,
      type,
      content,
      data,
      timestamp: new Date()
    };
    
    setConversation(prev => [...prev, message]);
    return message;
  };

  const handleConversationPipelineComplete = async () => {
    // Call API to get query results
    try {
      setIsLoading(true);
      setApiError(null);
      
      // Ensure we have a session ID before making the query
      // Check sessionStorage first, then state, then create new one
      let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
      if (!currentSessionId) {
        try {
          const sessionResponse = await createSession();
          currentSessionId = sessionResponse.sessionId;
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        } catch (error) {
          console.error('Failed to create session, generating local session ID:', error);
          currentSessionId = generateSessionId();
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        }
      } else if (currentSessionId !== sessionId) {
        // If we got it from sessionStorage but state is different, update state
        setSessionId(currentSessionId);
      }
      
      const response = await apiExecuteQuery({ 
        query: currentQuery, 
        sessionId: currentSessionId 
      });
      
      if (response.success && response.data) {
        // Use raw tableData for full table display, but also keep converted format for summary view
        const rawTableData = response.data.tableData || [];
        const conversationData = convertApiDataToConversationFormat(response.data);
    
    // Add response messages in sequence with delays
    setTimeout(() => {
          addConversationMessage('assistant-query', 'Query', { sql: response.data.sqlQuery });
    }, 150);
    
    setTimeout(() => {
          // Pass both raw and converted data - raw for full table, converted for summary
          addConversationMessage('assistant-data', 'Data', { 
            tableData: rawTableData,  // Full raw data for table display
            convertedData: conversationData  // Converted format for summary view
          });
    }, 300);
    
    setTimeout(() => {
      // Convert Chart.js format to Recharts format
      const chartType = response.data.visualization?.visualization?.type || 'default_bar';
      const rawChartData = response.data.visualization?.visualization?.chart_data;
      
      console.log('=== Chart Conversion Debug ===');
      console.log('Chart Type:', chartType);
      console.log('Raw Chart Data:', JSON.stringify(rawChartData, null, 2));
      console.log('Full Visualization Object:', response.data.visualization?.visualization);
      
      let convertedChartData: any[] = [];
      if (rawChartData) {
        convertedChartData = convertChartDataToRechartsFormat(rawChartData, chartType);
        console.log('Converted Chart Data:', JSON.stringify(convertedChartData, null, 2));
      } else {
        console.warn('No chart_data found in visualization object');
      }
      
      if (convertedChartData.length === 0) {
        console.warn('Converted chart data is empty!');
      }
      
      addConversationMessage('assistant-visualization', 'Visualization', { 
            description: response.data.visualization?.visualization?.title || 'Data visualization',
            query: currentQuery,
            type: chartType,
            chartData: convertedChartData,
            config: response.data.visualization?.visualization?.config || {}
      });
    }, 450);
    
    setTimeout(() => {
          addConversationMessage('assistant-insights', 'Insights', { 
            insights: response.data.insights || ['Analysis completed successfully'] 
          });
      setIsProcessingConversation(false);
          setIsLoading(false);
    }, 600);
      } else {
        throw new Error(response.error || 'Failed to execute query');
      }
    } catch (error) {
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsProcessingConversation(false);
      setIsLoading(false);
      
      // Add error message to conversation
      addConversationMessage('assistant-query', 'Error', { 
        error: errorMessage,
        message: 'Unable to process query. Please check your connection and try again.'
      });
    }
  };

  // Handle supervisor streaming events
  const handleSupervisorStream = (event: SupervisorStreamEvent) => {
    console.log('Handling supervisor stream event:', event.event_type);
    
    if (event.event_type === 'supervisor_message_start') {
      // Start a new streaming message
      const messageId = `msg-${Date.now()}-${Math.random()}`;
      streamingMessageIdRef.current = messageId;
      accumulatedStreamTextRef.current = '';
      
      console.log('Starting new streaming message:', messageId);
      
      const message: ConversationMessage = {
        id: messageId,
        type: 'assistant-streaming',
        content: '',
        timestamp: new Date(),
        isStreaming: true
      };
      
      setConversation(prev => [...prev, message]);
    } else if (event.event_type === 'supervisor_text_delta') {
      // Accumulate text from delta events
      const deltaEvent = event as SupervisorTextDeltaEvent;
      const delta = deltaEvent.data.delta;
      
      // Update accumulated text in ref
      accumulatedStreamTextRef.current += delta;
      
      console.log('Delta received:', {
        delta: delta.substring(0, 50),
        totalLength: accumulatedStreamTextRef.current.length,
        messageId: streamingMessageIdRef.current
      });
      
      // Update the streaming message with accumulated text
      const currentMessageId = streamingMessageIdRef.current;
      const currentText = accumulatedStreamTextRef.current;
      
      if (currentMessageId) {
        setConversation(prev => 
          prev.map(msg => 
            msg.id === currentMessageId 
              ? { ...msg, content: currentText }
              : msg
          )
        );
      }
    } else if (event.event_type === 'supervisor_message_stop') {
      // Finalize the streaming message
      const currentMessageId = streamingMessageIdRef.current;
      
      console.log('Stopping streaming message:', currentMessageId);
      
      if (currentMessageId) {
        setConversation(prev => 
          prev.map(msg => 
            msg.id === currentMessageId 
              ? { ...msg, isStreaming: false }
              : msg
          )
        );
      }
    } else if (event.event_type === 'supervisor_message') {
      // Final complete message - use the clean text from this event
      const messageEvent = event as SupervisorMessageEvent;
      const finalText = messageEvent.data.content[0]?.text || '';
      const currentMessageId = streamingMessageIdRef.current;
      
      console.log('Received final supervisor message:', {
        messageId: currentMessageId,
        textLength: finalText.length,
        text: finalText.substring(0, 100)
      });
      
      if (currentMessageId) {
        // Update with clean final text and mark as complete
        setConversation(prev => 
          prev.map(msg => 
            msg.id === currentMessageId 
              ? { ...msg, content: finalText, isStreaming: false }
              : msg
          )
        );
        streamingMessageIdRef.current = null;
        accumulatedStreamTextRef.current = '';
      }
    } else if (event.event_type === 'tool_execution_result') {
      // Handle tool execution results - add query, data, visualization to conversation
      const toolEvent = event as ToolExecutionResultEvent;
      
      console.log('Tool execution result in conversation:', toolEvent.tool_name);
      
      // Add SQL query message
      if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.query) {
        addConversationMessage('assistant-query', 'Query', { sql: toolEvent.data.result.query });
      }
      
      // Add data message
      if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.data) {
        addConversationMessage('assistant-data', 'Data', { 
          tableData: toolEvent.data.result.data,
          convertedData: toolEvent.data.result.data
        });
      }
      
      // Add visualization message
      if (toolEvent.tool_name === 'visualization_agent_tool' && toolEvent.data?.result?.visualization) {
        const viz = toolEvent.data.result.visualization;
        addConversationMessage('assistant-visualization', 'Visualization', {
          description: viz.title || 'Data visualization',
          type: viz.type || viz.chart_type,
          chartData: viz.chart_data,
          config: viz.config
        });
      }
      
      // Add insights message if available
      if (toolEvent.tool_name === 'visualization_agent_tool' && toolEvent.data?.result?.visualization?.insights) {
        addConversationMessage('assistant-insights', 'Insights', {
          insights: toolEvent.data.result.visualization.insights
        });
      }
    }
  };

  const processConversationQuery = async (queryText: string) => {
    try {
      setIsProcessingConversation(true);
      setCurrentQuery(queryText);
      setApiError(null);
      
      // Clear any existing timers
      clearConversationTimers();
      
      // Add user message
      addConversationMessage('user', queryText);
      
      // Ensure we have a session ID
      let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
      if (!currentSessionId) {
        try {
          const sessionResponse = await createSession();
          currentSessionId = sessionResponse.sessionId;
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        } catch (error) {
          console.error('Failed to create session, generating local session ID:', error);
          currentSessionId = generateSessionId();
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        }
      } else if (currentSessionId !== sessionId) {
        setSessionId(currentSessionId);
      }
      
      // Call API with supervisor stream handler and progress callback
      const response = await apiExecuteQuery({ 
        query: queryText, 
        sessionId: currentSessionId,
        onProgress: handlePipelineProgress,  // Track pipeline stages in conversation mode
        onSupervisorStream: handleSupervisorStream
      });
      
      // If we get a response with data, we can optionally display it
      // For now, just mark as complete
      setIsProcessingConversation(false);
      
      // Save to recent queries
      try {
        await saveRecentQueryToBackend(queryText);
        const updatedRecent = await getRecentQueries();
        setRecentQueries(updatedRecent);
      } catch (error) {
        console.error('Failed to save recent query:', error);
      }
      
    } catch (error) {
      console.error('Error processing conversation query:', error);
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsProcessingConversation(false);
      
      // Add error message to conversation
      addConversationMessage('assistant-streaming', errorMessage);
    }
  };

  const saveConversation = () => {
    if (conversation.length === 0) return;
    
    const title = conversation.find(msg => msg.type === 'user')?.content.slice(0, 50) + '...' || 'Untitled Conversation';
    const newConversation = {
      id: `conv-${Date.now()}`,
      title,
      messages: conversation,
      timestamp: new Date()
    };
    
    setSavedConversations(prev => [newConversation, ...prev]);
  };

  const clearConversation = () => {
    setConversation([]);
  };

  const handleLogsComplete = () => {
    // Session tracing logs completed - pipeline updates now come from backend events via handlePipelineProgress
    // No longer need to manually animate steps here
  };

  const executeQuery = async (queryText: string, _isRetry = false) => {
    if (viewMode === 'conversation') {
      processConversationQuery(queryText);
      return;
    }

    // Clear old results immediately when new query starts
    setIsViewingRecentQuery(false); // Reset flag - we're executing a new query
    setQueryResult(null);
    setSessionLogs([]); // Clear previous session logs
    clearAllTimers();
    setCurrentQuery(queryText);
    setQuery('');
    setAppState('tracing');
    setIsAnimating(true);
    setIsLoading(true);
    setApiError(null);
    resetSteps();
    setSessionKey(prev => prev + 1);
    
    // Note: questionsAsked is now tracked in accumulatedSessionMetrics when metrics are extracted from response

    // Create or get session ID - ensure we have one before making query
    // Check sessionStorage first, then state, then create new one
    let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
    if (!currentSessionId) {
      try {
        const sessionResponse = await createSession();
        currentSessionId = sessionResponse.sessionId;
        setSessionId(currentSessionId);
        sessionStorage.setItem('quinsight-session-id', currentSessionId);
      } catch (error) {
        console.error('Failed to create session, generating local session ID:', error);
        // Generate a local session ID if createSession fails
        currentSessionId = generateSessionId();
        setSessionId(currentSessionId);
        sessionStorage.setItem('quinsight-session-id', currentSessionId);
      }
    } else if (currentSessionId !== sessionId) {
      // If we got it from sessionStorage but state is different, update state
      setSessionId(currentSessionId);
    }

    // Call API to execute query with the session ID and progress callback
    try {
      const response = await apiExecuteQuery({ 
        query: queryText, 
        sessionId: currentSessionId,
        onProgress: handlePipelineProgress
      });
      
      if (response.success && response.data) {
        setQueryResult(response);
        setApiError(null);
        setIsAnimating(false);
        setAppState('results');
        
        // Extract metrics from agent_metrics_combined (backend provides cumulative totals)
        // Note: questionsAsked is tracked on frontend, not from backend
        if (response.agent_metrics_combined) {
          const metrics = extractMetricsFromAgentMetrics(response.agent_metrics_combined);
          setAccumulatedSessionMetrics(prev => ({
            ...metrics,
            questionsAsked: prev.questionsAsked + 1, // Increment frontend question count
          }));
        } else {
          // If no metrics, still increment question count
          setAccumulatedSessionMetrics(prev => ({
            ...prev,
            questionsAsked: prev.questionsAsked + 1,
          }));
        }
        
        // Save to recent queries after successful completion (only for regular queries, not FAQ)
        try {
          // Save to backend first (awaited to ensure completion)
          await saveRecentQueryToBackend(queryText);
          // Refresh recent queries from backend after successful save
          const updatedRecentQueries = await getRecentQueries();
          setRecentQueries(updatedRecentQueries);
        } catch (error) {
          // Non-critical: both functions handle errors internally, but catch here as defensive programming
          console.error('Error in recent queries save/refresh flow:', error);
          // Still try to refresh the list in case it was saved despite the error
          const updatedRecentQueries = await getRecentQueries();
          setRecentQueries(updatedRecentQueries);
        }
        
        // Backend sends all completion events via pipeline progress - no manual step updates needed
      } else {
        throw new Error(response.error || 'Failed to execute query');
      }
    } catch (error) {
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsLoading(false);
      setAppState('empty');
    }
  };

  const handleFaqClick = async (questionId: string, questionText: string) => {
    // Check if we're in conversation mode
    if (viewMode === 'conversation') {
      // Handle FAQ in conversation mode with streaming
      try {
        setIsProcessingConversation(true);
        setCurrentQuery(questionText);
        setApiError(null);
        
        // Clear any existing timers
        clearConversationTimers();
        
        // Add user message
        addConversationMessage('user', questionText);
        
        // Create or get session ID
        let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
        if (!currentSessionId) {
          try {
            const sessionResponse = await createSession();
            currentSessionId = sessionResponse.sessionId;
            setSessionId(currentSessionId);
            sessionStorage.setItem('quinsight-session-id', currentSessionId);
          } catch (error) {
            console.error('Failed to create session, generating local session ID:', error);
            currentSessionId = generateSessionId();
            setSessionId(currentSessionId);
            sessionStorage.setItem('quinsight-session-id', currentSessionId);
          }
        } else if (currentSessionId !== sessionId) {
          setSessionId(currentSessionId);
        }
        
        // Call FAQ API with supervisor stream handler and progress callback
        const response = await executeFaqById(
          questionId, 
          currentSessionId, 
          0, 
          handlePipelineProgress, // onProgress callback to track stages
          handleSupervisorStream // onSupervisorStream callback
        );
        
        setIsProcessingConversation(false);
        
        // Save to recent queries
        try {
          await saveRecentQueryToBackend(questionText);
          const updatedRecent = await getRecentQueries();
          setRecentQueries(updatedRecent);
        } catch (error) {
          console.error('Failed to save recent query:', error);
        }
        
      } catch (error) {
        console.error('Error processing FAQ in conversation mode:', error);
        const errorMessage = handleApiError(error);
        setApiError(errorMessage);
        setIsProcessingConversation(false);
        
        // Add error message to conversation
        addConversationMessage('assistant-streaming', errorMessage);
      }
      
      return;
    }
    
    // Dashboard mode handling
    // Execute FAQ query using the ID-based endpoint
    // Clear old results immediately when new query starts
    setIsViewingRecentQuery(false); // Reset flag - we're executing a new query
    setQueryResult(null);
    setSessionLogs([]); // Clear previous session logs
    clearAllTimers();
    setCurrentQuery(questionText);
    setQuery('');
    setAppState('tracing');
    setIsAnimating(true);
    setIsLoading(true);
    setApiError(null);
    resetSteps();
    setSessionKey(prev => prev + 1);
    
    // Note: questionsAsked is now tracked in accumulatedSessionMetrics when metrics are extracted from response

    // Create or get session ID - ensure we have one (FAQ queries don't require session ID, but we'll maintain consistency)
    // Check sessionStorage first, then state, then create new one
    let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
    if (!currentSessionId) {
      try {
        const sessionResponse = await createSession();
        currentSessionId = sessionResponse.sessionId;
        setSessionId(currentSessionId);
        sessionStorage.setItem('quinsight-session-id', currentSessionId);
      } catch (error) {
        console.error('Failed to create session, generating local session ID:', error);
        currentSessionId = generateSessionId();
        setSessionId(currentSessionId);
        sessionStorage.setItem('quinsight-session-id', currentSessionId);
      }
    } else if (currentSessionId !== sessionId) {
      // If we got it from sessionStorage but state is different, update state
      setSessionId(currentSessionId);
    }

    // Call FAQ API endpoint with progress callback
    try {
      console.log('Calling executeFaqById with questionId:', questionId, 'sessionId:', currentSessionId);
      const response = await executeFaqById(questionId, currentSessionId, 0, handlePipelineProgress);
      console.log('FAQ execution response:', response);
      
      if (response.success && response.data) {
        setQueryResult(response);
        setApiError(null);
        setIsAnimating(false);
        setAppState('results');
        
        // Extract metrics from agent_metrics_combined (backend provides cumulative totals)
        // Note: questionsAsked is tracked on frontend, not from backend
        if (response.agent_metrics_combined) {
          const metrics = extractMetricsFromAgentMetrics(response.agent_metrics_combined);
          setAccumulatedSessionMetrics(prev => ({
            ...metrics,
            questionsAsked: prev.questionsAsked + 1, // Increment frontend question count
          }));
        } else {
          // If no metrics, still increment question count
          setAccumulatedSessionMetrics(prev => ({
            ...prev,
            questionsAsked: prev.questionsAsked + 1,
          }));
        }
        
        // FAQ queries are NOT saved to recent queries (backend handles this)
        // No need to call saveRecentQuery here
        
        // Backend sends all completion events via pipeline progress - no manual step updates needed
      } else {
        throw new Error(response.error || 'Failed to execute FAQ query');
      }
    } catch (error) {
      console.error('FAQ execution error:', error);
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsLoading(false);
      setIsAnimating(false);
      setAppState('empty');
      clearAllTimers();
    }
  };

  const handleRecentQueryClick = async (recentQuery: RecentQuery) => {
    // Recent queries from backend only have question_text, not full results
    // So we need to execute the query again to get the results
    setIsViewingRecentQuery(false); // We're executing it, so show pipeline
    await executeQuery(recentQuery.question_text);
  };

  const handleFaqConversationComplete = async (questionId: string, questionText: string) => {
    // Call FAQ API endpoint for conversation mode
    try {
      setIsLoading(true);
      setApiError(null);
      
      // Ensure we have a session ID for FAQ query in conversation mode
      // Check sessionStorage first, then state, then create new one
      let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
      if (!currentSessionId) {
        try {
          const sessionResponse = await createSession();
          currentSessionId = sessionResponse.sessionId;
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        } catch (error) {
          console.error('Failed to create session, generating local session ID:', error);
          currentSessionId = generateSessionId();
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        }
      } else if (currentSessionId !== sessionId) {
        // If we got it from sessionStorage but state is different, update state
        setSessionId(currentSessionId);
      }
      
      console.log('Calling executeFaqById with questionId:', questionId, 'sessionId:', currentSessionId);
      const response = await executeFaqById(questionId, currentSessionId);
      console.log('FAQ execution response:', response);
      console.log('FAQ response data structure:', JSON.stringify(response.data, null, 2));
      
      if (response.success && response.data) {
        // Convert API data to conversation format (with error handling)
        let conversationData: any[] = [];
        try {
          conversationData = convertApiDataToConversationFormat(response.data);
        } catch (error) {
          console.error('Error converting API data to conversation format:', error);
          conversationData = [];
        }
    
        // Add response messages in sequence with delays
        setTimeout(() => {
          try {
            addConversationMessage('assistant-query', 'Query', { sql: response.data.sqlQuery || '' });
          } catch (error) {
            console.error('Error adding query message:', error);
          }
        }, 150);
        
        setTimeout(() => {
          try {
            // Pass both raw and converted data - raw for full table, converted for summary
            const rawTableData = response.data.tableData || [];
            addConversationMessage('assistant-data', 'Data', { 
              tableData: rawTableData,  // Full raw data for table display
              convertedData: conversationData  // Converted format for summary view
            });
          } catch (error) {
            console.error('Error adding data message:', error);
          }
        }, 300);
        
        setTimeout(() => {
          try {
            // Convert Chart.js format to Recharts format
            const chartType = response.data.visualization?.visualization?.type || 'default_bar';
            const rawChartData = response.data.visualization?.visualization?.chart_data;
            
            console.log('=== FAQ Chart Conversion Debug ===');
            console.log('Chart Type:', chartType);
            console.log('Raw Chart Data:', JSON.stringify(rawChartData, null, 2));
            console.log('Full visualization object:', response.data.visualization);
            
            let convertedChartData: any[] = [];
            if (rawChartData) {
              convertedChartData = convertChartDataToRechartsFormat(rawChartData, chartType);
              console.log('Converted Chart Data:', JSON.stringify(convertedChartData, null, 2));
            } else {
              console.warn('No chart_data found in FAQ visualization object');
            }
            
            if (convertedChartData.length === 0) {
              console.warn('Converted FAQ chart data is empty!');
            }
            
            addConversationMessage('assistant-visualization', 'Visualization', { 
              description: response.data.visualization?.visualization?.title || 'Data visualization',
              query: questionText,
              type: chartType,
              chartData: convertedChartData,
              config: response.data.visualization?.visualization?.config || {}
            });
          } catch (error) {
            console.error('Error adding visualization message:', error);
          }
        }, 450);
        
        setTimeout(() => {
          try {
            const insights = response.data.insights || 
                           response.data.visualization?.insights?.key_findings || 
                           ['Analysis completed successfully'];
            addConversationMessage('assistant-insights', 'Insights', { insights });
            setIsProcessingConversation(false);
            setIsLoading(false);
          } catch (error) {
            console.error('Error adding insights message:', error);
            setIsProcessingConversation(false);
            setIsLoading(false);
          }
        }, 600);
      } else {
        throw new Error(response.error || 'Failed to execute FAQ query');
      }
    } catch (error) {
      console.error('FAQ execution error:', error);
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsProcessingConversation(false);
      setIsLoading(false);
      
      // Add error message to conversation
      addConversationMessage('assistant-query', 'Error', { 
        error: errorMessage,
        message: 'Unable to process FAQ query. Please check your connection and try again.'
      });
    }
  };

  const handleQuerySubmit = (queryText: string) => {
    executeQuery(queryText);
  };

  const handleRetry = () => {
    if (currentQuery) {
      executeQuery(currentQuery, true);
    }
  };

  const handleSaveQuery = async (queryToSave: string) => {
    // Get SQL query from current query result
    const sqlQuery = queryResult?.data?.sqlQuery || '';
    
    if (!sqlQuery) {
      console.warn('Cannot save query: SQL query not available');
      return;
    }
    
    // Check if query already exists
    const existingQuery = savedQueries.find(q => q.question_text === queryToSave);
    if (existingQuery) {
      console.log('Query already saved:', existingQuery);
      return;
    }
    
    // Optimistic update: Add to local state immediately with temporary ID
    const tempId = `temp-${Date.now()}`;
    const optimisticQuery: SavedQuery = {
      id: tempId,
      question_text: queryToSave,
      sql_query: sqlQuery,
    };
    setSavedQueries(prev => [...prev, optimisticQuery]);
    
    // Save to backend
    try {
      await apiSaveQuery(queryToSave, sqlQuery);
      
      // After successful save, refresh saved queries from backend to get the real ID
      const saved = await getSavedQueries();
      setSavedQueries(saved);
    } catch (error) {
      console.error('Failed to save query to backend:', error);
      // Revert optimistic update on error
      setSavedQueries(prev => prev.filter(q => q.id !== tempId));
      // Optionally, show an error message to the user
    }
  };

  const handleDeleteSavedQuery = async (queryId: string) => {
    try {
      // Optimistic update: Remove from local state immediately
      setSavedQueries(prev => prev.filter(q => q.id !== queryId));
      
      // Delete from backend
      await deleteSavedQuery(queryId);
      
      // Refresh saved queries from backend to ensure sync
      const saved = await getSavedQueries();
      setSavedQueries(saved);
      
      console.log('Successfully deleted saved query:', queryId);
    } catch (error) {
      console.error('Failed to delete saved query:', error);
      // On error, refresh from backend to revert optimistic update
      try {
        const saved = await getSavedQueries();
        setSavedQueries(saved);
      } catch (refreshError) {
        console.error('Failed to refresh saved queries after delete error:', refreshError);
      }
      // Optionally, show an error message to the user
    }
  };

  // Load saved queries from API on mount
  // Saved queries are now loaded via useAppData hook (only when authenticated)
  // This is handled in the useAppData hook above

  useEffect(() => {
    return () => {
      clearAllTimers();
      clearConversationTimers();
    };
  }, []);

  const getCurrentStatus = () => {
    if (appState === 'results') return { text: 'Complete', icon: CheckCircle, color: 'text-green-400' };
    if (appState === 'running') {
      // Use the current stage name from pipeline progress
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

  const renderConversationView = () => (
    <div className="flex flex-1 min-h-0 relative h-full">
      {/* Left Sidebar with Collapse Functionality */}
      <div className={`transition-all duration-300 ease-in-out ${isLeftSidebarCollapsed ? 'w-0' : 'w-80'} flex-shrink-0 h-full`}>
        <div className={`${isLeftSidebarCollapsed ? 'opacity-0 pointer-events-none' : 'opacity-100'} transition-opacity duration-300 h-full`}>
          <Sidebar 
            onFaqClick={handleFaqClick} 
            savedQueries={savedQueries}
            faqQueries={faqQueries}
            recentQueries={recentQueries}
            systemMetrics={systemMetrics}
            onRecentQueryClick={handleRecentQueryClick}
            onDeleteSavedQuery={handleDeleteSavedQuery}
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
                  <Card className="p-4 hover:bg-card/80 cursor-pointer transition-colors" onClick={() => executeQuery("Revenue this month")}>
                    <h4 className="text-primary mb-2">Revenue Analysis</h4>
                    <p className="text-sm text-muted-foreground">Get insights on monthly revenue</p>
                  </Card>
                  <Card className="p-4 hover:bg-card/80 cursor-pointer transition-colors" onClick={() => executeQuery("Top 5 publishers by Media Margin$")}>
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
              onChange={setQuery}
              onSubmit={handleQuerySubmit}
              onRetry={handleRetry}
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

  const renderDashboardView = () => (
    <>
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
            onFaqClick={handleFaqClick} 
            savedQueries={savedQueries}
            faqQueries={faqQueries}
            recentQueries={recentQueries}
            systemMetrics={systemMetrics}
            onRecentQueryClick={handleRecentQueryClick}
            onDeleteSavedQuery={handleDeleteSavedQuery}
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
                  onChange={setQuery}
                  onSubmit={handleQuerySubmit}
                  onRetry={handleRetry}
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
                    onSaveQuery={handleSaveQuery}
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
                            handleFaqClick(faq001.id, faq001.question);
                          } else {
                            // Fallback if FAQ not loaded yet
                            executeQuery("Revenue this month");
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
                            handleFaqClick(faq008.id, faq008.question);
                          } else {
                            // Fallback if FAQ not loaded yet
                            executeQuery("Top 5 publishers by Media Margin$");
                          }
                        }}
                      >
                        <h3 className="text-primary mb-2">Publisher Performance</h3>
                        <p className="text-sm text-muted-foreground">Discover top performing publishers</p>
                      </Card>
                      {/* Demographics Impact - Leave as is for now */}
                      <Card className="p-4 hover:bg-card/80 cursor-pointer transition-colors backdrop-blur-sm bg-card/60" onClick={() => executeQuery("How are consumer demographics impacting mm%")}>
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
    </>
  );

  // Show loading state while checking authentication
  if (isCheckingAuth) {
    return (
      <div className="h-screen w-screen bg-background dark flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Checking authentication...</p>
        </div>
      </div>
    );
  }

  // Show login screen if not authenticated
  if (!isAuthenticated) {
    return <Login onLogin={handleLogin} />;
  }

  // Show role selection screen if authenticated but no role selected
  if (showRoleSelection) {
    return (
      <RoleSelection
        onRoleSelected={handleRoleSelected}
        userName={userInfo?.name}
        userEmail={userInfo?.email}
      />
    );
  }

  return (
    <div className="h-screen bg-background text-foreground dark flex flex-col">
      <Header 
        role={selectedRole?.name || 'Select Role'} 
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        onSignOut={handleSignOut}
        onLogoClick={resetDashboard}
        userInitials={userInfo?.name ? userInfo.name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 3) : (userInfo?.email ? userInfo.email.substring(0, 3).toUpperCase() : 'ZJB')}
      />

      {/* Render content based on view mode */}
      {viewMode === 'dashboard' ? renderDashboardView() : renderConversationView()}
    </div>
  );
}