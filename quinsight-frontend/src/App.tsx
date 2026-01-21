import { useState, useEffect, useRef } from "react";
import { Header } from "./components/Header";
import { DashboardView } from "./components/DashboardView";
import { ConversationView, type ConversationMessage, type ConversationMessageType } from "./components/ConversationView";
import { Login } from "./components/Login";
import { RoleSelection } from "./components/RoleSelection";
import { Loader2, CheckCircle } from "lucide-react";
import { type ExecutionStep } from "./components/ExecutionStepper";
import { type LogEntry } from "./components/SessionTracing";
import { updateStepsSequentially, getCurrentActiveStage, getCurrentStageName } from "./utils/pipelineProgress";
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
// Pipeline progress utilities are now handled in DashboardView and ConversationView components
import { saveSessionMetrics, getSessionMetrics, clearSessionMetrics } from "./utils/sessionMetricsStorage";
import { transformVisualization } from "./utils/visualizationTransformer";
import { 
  extractMetricsFromAgentMetrics, 
  createEmptySessionMetrics 
} from "./utils/sessionMetrics";
// import logoImage from 'figma:asset/e8407959466fc3dfc24991fc33f93d75f5149e73.png';
// TODO: Replace with actual logo image
// const logoImage = '/vite.svg'; // Placeholder - replace with your logo

type AppState = 'empty' | 'tracing' | 'running' | 'results';
type ViewMode = 'dashboard' | 'conversation';

// Execution steps for pipeline visualization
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
  const [isAnimating, setIsAnimating] = useState(false);
  const [savedQueries, setSavedQueries] = useState<SavedQuery[]>([]);
  const [sessionKey, setSessionKey] = useState(0);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [sessionLogs, setSessionLogs] = useState<LogEntry[]>([]);
  const [_isLoading, setIsLoading] = useState(false);
  // questionsAsked is now tracked in accumulatedSessionMetrics
  const [isViewingRecentQuery, setIsViewingRecentQuery] = useState(false);

  // Pipeline steps state for dashboard and conversation modes
  const [steps, setSteps] = useState<ExecutionStep[]>(executionSteps);
  const [_conversationSteps, setConversationSteps] = useState<ExecutionStep[]>(executionSteps);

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
  const [conversationSessionKey, _setConversationSessionKey] = useState(0);
  const [savedConversations, setSavedConversations] = useState<{id: string, title: string, messages: ConversationMessage[], timestamp: Date}[]>([]);
  const [_thinkingMessages, setThinkingMessages] = useState<ConversationMessage[]>([]); // Store intermediate thinking messages
  
  // Use refs for streaming to avoid closure issues
  const streamingMessageIdRef = useRef<string | null>(null);
  const accumulatedStreamTextRef = useRef<string>('');
  const previousMessageIdsRef = useRef<string[]>([]); // Track all message IDs to identify intermediate messages
  const finalMessageProcessedRef = useRef<Set<string>>(new Set()); // Track which message IDs have received final supervisor_message
  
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

  // @ts-ignore - Unused function, kept for potential future use
  const _resetConversationSteps = () => {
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

  // Toggle sidebar functions
  // @ts-ignore - Unused function, kept for potential future use
  const _toggleLeftSidebar = () => {
    setIsLeftSidebarCollapsed(prev => !prev);
  };

  // @ts-ignore - Unused function, kept for potential future use
  const _toggleRightSidebar = () => {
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

  // @ts-ignore - Unused function, kept for potential future use
  const _handleConversationPipelineComplete = async () => {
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
          // Also pass KPIs from visualization for display
          addConversationMessage('assistant-data', 'Data', {
            tableData: rawTableData,  // Full raw data for table display
            convertedData: conversationData,  // Converted format for summary view
            kpis: response.data.visualization?.kpis || []  // KPIs for summary display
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
          // Pass full insights structure with key_findings, strategic_analysis, recommendations
          const rawInsights = response.data.insights;
          const rawVizInsights = response.data.visualization?.insights;
          const insightsData = (typeof rawInsights === 'object' && !Array.isArray(rawInsights)) 
            ? rawInsights as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] }
            : {} as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] };
          const vizInsights = (typeof rawVizInsights === 'object' && !Array.isArray(rawVizInsights))
            ? rawVizInsights as { key_findings?: any[]; recommendations?: any[] }
            : {} as { key_findings?: any[]; recommendations?: any[] };
          addConversationMessage('assistant-insights', 'Insights', {
            key_findings: insightsData.key_findings || vizInsights.key_findings || [],
            strategic_analysis: insightsData.strategic_analysis || [],
            recommendations: insightsData.recommendations || vizInsights.recommendations || []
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
    console.log('[SUPERVISOR_STREAM_HANDLER] Handling supervisor stream event:', event.event_type);
    
    if (event.event_type === 'supervisor_message_start') {
      // When a new message starts, check if there's a previous message in conversation
      // If yes, move it to thinking messages (it was intermediate)
      const previousMessageId = streamingMessageIdRef.current;
      
      // Start a new streaming message
      const messageId = `msg-${Date.now()}-${Math.random()}`;
      streamingMessageIdRef.current = messageId;
      accumulatedStreamTextRef.current = '';
      
      console.log('[SUPERVISOR_STREAM_HANDLER] Starting new streaming message:', messageId, 'Previous:', previousMessageId);
      
      const newMessage: ConversationMessage = {
        id: messageId,
        type: 'assistant-streaming',
        content: '',
        timestamp: new Date(),
        isStreaming: true
      };
      
      // Combine both operations in a single state update to avoid race conditions
      setConversation(prev => {
        // Find and move previous message to thinking if it exists
        if (previousMessageId) {
          const previousMessage = prev.find(msg => msg.id === previousMessageId);
          if (previousMessage && previousMessage.type === 'assistant-streaming') {
            console.log('[SUPERVISOR_STREAM_HANDLER] Moving previous message to thinking:', previousMessageId);
            // Move to thinking messages
            setThinkingMessages(thinkingPrev => [...thinkingPrev, {
              ...previousMessage,
              isStreaming: false
            }]);
            // Track this as an intermediate message
            previousMessageIdsRef.current.push(previousMessageId);
            // Remove from conversation and add new message
            return prev.filter(msg => msg.id !== previousMessageId).concat(newMessage);
          }
        }
        // No previous message, just add new message
        return [...prev, newMessage];
      });
      
      // Reset final message flag for new message
      finalMessageProcessedRef.current.delete(messageId);
    } else if (event.event_type === 'supervisor_text_delta') {
      // Accumulate text from delta events
      const deltaEvent = event as SupervisorTextDeltaEvent;
      const delta = deltaEvent.data.delta;
      const currentMessageId = streamingMessageIdRef.current;
      
      // Skip deltas if final message already processed (to prevent content duplication)
      if (currentMessageId && finalMessageProcessedRef.current.has(currentMessageId)) {
        console.log('[SUPERVISOR_STREAM_HANDLER] Skipping delta - final message already received for:', currentMessageId);
        return;
      }
      
      // Update accumulated text in ref
      accumulatedStreamTextRef.current += delta;
      
      console.log('[SUPERVISOR_STREAM_HANDLER] Delta received:', {
        delta: delta.substring(0, 50),
        totalLength: accumulatedStreamTextRef.current.length,
        messageId: currentMessageId
      });
      
      // Update the streaming message with accumulated text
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
      // Message stream stopped - just mark as not streaming
      // The final content will come from supervisor_message event
      const currentMessageId = streamingMessageIdRef.current;
      
      console.log('[SUPERVISOR_STREAM_HANDLER] Stopping streaming message:', currentMessageId);
      
      if (currentMessageId) {
        // Mark as not streaming - content will be updated by supervisor_message event
        setConversation(prev => 
          prev.map(msg => 
            msg.id === currentMessageId 
              ? { ...msg, isStreaming: false }
              : msg
          )
        );
      }
    } else if (event.event_type === 'supervisor_message') {
      // Complete message received - use the clean text from this event
      const messageEvent = event as SupervisorMessageEvent;
      const contentItem = messageEvent.data.content[0];

      // Handle toolUse messages - add to thinking indicator
      if (contentItem?.toolUse) {
        const toolName = contentItem.toolUse.name;
        const toolId = contentItem.toolUse.toolUseId;

        // Map tool names to friendly display names
        const toolDisplayNames: Record<string, string> = {
          'metadata_agent_tool': 'Analyzing metadata and schema...',
          'query_exec_agent_tool': 'Generating and executing SQL query...',
          'visualization_agent_tool': 'Creating visualization and insights...',
        };

        const displayMessage = toolDisplayNames[toolName] || `Running ${toolName}...`;

        console.log('[SUPERVISOR_STREAM_HANDLER] Tool called:', toolName);

        // Add to session logs
        setSessionLogs(prevLogs => {
          const logId = `tool_${toolId}`;
          // Check if already exists
          if (prevLogs.find(log => log.id === logId)) {
            return prevLogs;
          }
          return [...prevLogs, {
            id: logId,
            message: displayMessage,
            status: 'running' as const,
            timestamp: new Date()
          }];
        });
        return;
      }

      // Handle toolResult messages - mark tool as completed
      if (contentItem?.toolResult) {
        const toolId = contentItem.toolResult.toolUseId;
        const status = contentItem.toolResult.status;

        console.log('[SUPERVISOR_STREAM_HANDLER] Tool result:', toolId, status);

        // Update the tool log entry to completed
        setSessionLogs(prevLogs =>
          prevLogs.map(log =>
            log.id === `tool_${toolId}`
              ? { ...log, status: 'completed' as const, duration: (new Date().getTime() - log.timestamp.getTime()) / 1000 }
              : log
          )
        );
        return;
      }

      // Skip messages without text content
      if (!contentItem?.text) {
        console.log('[SUPERVISOR_STREAM_HANDLER] Skipping supervisor_message (no text content)');
        return;
      }

      const finalText = contentItem.text;
      const currentMessageId = streamingMessageIdRef.current;

      console.log('[SUPERVISOR_STREAM_HANDLER] Received supervisor message with text:', {
        messageId: currentMessageId,
        textLength: finalText.length,
        text: finalText.substring(0, 100),
        hasPreviousMessages: previousMessageIdsRef.current.length > 0,
        alreadyProcessed: currentMessageId ? finalMessageProcessedRef.current.has(currentMessageId) : false
      });

      // Prevent duplicate processing of final message
      if (currentMessageId && finalMessageProcessedRef.current.has(currentMessageId)) {
        console.log('[SUPERVISOR_STREAM_HANDLER] Final message already processed for:', currentMessageId, '- skipping');
        return;
      }

      // Mark as processed to prevent duplicate updates
      if (currentMessageId) {
        finalMessageProcessedRef.current.add(currentMessageId);
      }

      // Try to parse as JSON final_response
      let parsedResponse = null;
      try {
        // Try to extract JSON from the text (may be wrapped in markdown code blocks)
        let jsonText = finalText.trim();
        // Remove markdown code blocks if present
        if (jsonText.startsWith('```json')) {
          jsonText = jsonText.replace(/^```json\s*/, '').replace(/\s*```$/, '');
        } else if (jsonText.startsWith('```')) {
          jsonText = jsonText.replace(/^```\s*/, '').replace(/\s*```$/, '');
        }

        console.log('[SUPERVISOR_STREAM_HANDLER] Attempting to parse JSON:', jsonText.substring(0, 200));

        const parsed = JSON.parse(jsonText);
        // Check if it's a valid final_response structure
        if ((parsed.type === 'final_response' || parsed.query !== undefined) &&
            (Array.isArray(parsed.data) || parsed.visualization || parsed.insights)) {
          parsedResponse = parsed;
          console.log('[SUPERVISOR_STREAM_HANDLER] Parsed JSON final_response:', {
            hasQuery: !!parsed.query,
            hasData: !!parsed.data,
            dataLength: Array.isArray(parsed.data) ? parsed.data.length : 0,
            hasVisualization: !!parsed.visualization,
            hasInsights: !!parsed.insights
          });
        } else {
          console.log('[SUPERVISOR_STREAM_HANDLER] JSON parsed but not a valid final_response structure');
        }
      } catch (e) {
        // Not JSON or invalid JSON - will display as text
        console.log('[SUPERVISOR_STREAM_HANDLER] Message is not JSON, displaying as text. Error:', e);
      }

      if (parsedResponse) {
        // Check if this is a simple message (all pipeline fields are "not_called")
        const isConversationalResponse =
          parsedResponse.query === 'not_called' &&
          parsedResponse.data === 'not_called' &&
          parsedResponse.visualization === 'not_called' &&
          parsedResponse.insights === 'not_called';

        if (isConversationalResponse) {
          // Build message from explicit message field OR from non-standard fields
          let messageText = parsedResponse.message || '';

          // If no explicit message, build from other fields in the response
          if (!messageText) {
            const standardFields = ['type', 'query', 'data', 'visualization', 'insights', 'message'];
            const extraFields = Object.keys(parsedResponse).filter(k => !standardFields.includes(k));

            if (extraFields.length > 0) {
              const messageParts: string[] = [];
              for (const key of extraFields) {
                const value = parsedResponse[key];
                const formattedKey = key.replace(/_/g, ' ').replace(/\b\w/g, (c: string) => c.toUpperCase());

                if (Array.isArray(value)) {
                  const items = value.map((item: any) => {
                    if (typeof item === 'object' && item !== null) {
                      // Format object items (like conversation_history entries)
                      return '  - ' + Object.entries(item).map(([k, v]) => `${k}: ${v}`).join(', ');
                    }
                    return `  - ${item}`;
                  });
                  messageParts.push(`**${formattedKey}:**\n${items.join('\n')}`);
                } else if (typeof value === 'string') {
                  messageParts.push(`**${formattedKey}:** ${value}`);
                }
              }
              messageText = messageParts.join('\n\n');
            }
          }

          // Only display if we have message content
          if (messageText) {
            console.log('[SUPERVISOR_STREAM_HANDLER] Conversational response detected, displaying as text:', messageText?.substring(0, 200));

            // Remove the streaming message and add a clean completed message
            setIsProcessingConversation(false);
            setConversation(prev => {
              // Remove the streaming message if exists
              const filtered = currentMessageId
                ? prev.filter(msg => msg.id !== currentMessageId)
                : prev;
              // Add the completed message
              const newMessage: ConversationMessage = {
                id: `simple-msg-${Date.now()}`,
                type: 'assistant-streaming',
                content: messageText,
                timestamp: new Date(),
                isStreaming: false
              };
              return [...filtered, newMessage];
            });
            accumulatedStreamTextRef.current = '';
            return;
          } else {
            console.log('[SUPERVISOR_STREAM_HANDLER] Conversational response with no content, skipping display');
          }
        }

        // Remove the streaming message if exists
        if (currentMessageId) {
          setConversation(prev => prev.filter(msg => msg.id !== currentMessageId));
        }

        // Add pipeline completed message
        addConversationMessage('assistant-pipeline', 'Pipeline', {});

        // Add query message
        if (parsedResponse.query && parsedResponse.query !== 'not_called') {
          setTimeout(() => {
            addConversationMessage('assistant-query', 'Query', { sql: parsedResponse.query });
          }, 100);
        }

        // Add data message with KPIs
        setTimeout(() => {
          const tableData = parsedResponse.data === 'not_called' ? [] : (parsedResponse.data || []);
          const kpis = parsedResponse.visualization?.kpis || [];
          addConversationMessage('assistant-data', 'Data', {
            tableData: tableData,
            convertedData: tableData,
            kpis: kpis
          });
        }, 200);

        // Add visualization message using universal transformer
        if (parsedResponse.visualization && parsedResponse.visualization !== 'not_called') {
          setTimeout(() => {
            const viz = parsedResponse.visualization;

            // Use the universal visualization transformer
            // Canonical format: visualization.chart.chart_data.data
            const transformed = transformVisualization(viz);

            console.log('[SUPERVISOR_STREAM_HANDLER] Visualization transformed:', {
              chartType: transformed.chartType,
              chartDataLength: transformed.chartData.length,
              chartDataSample: transformed.chartData.slice(0, 2),
              dataKeys: transformed.dataKeys,
              rawVisualization: viz
            });

            addConversationMessage('assistant-visualization', 'Visualization', {
              description: transformed.title,
              type: transformed.chartType,
              chartData: transformed.chartData,
              config: transformed.config,
              dataKeys: transformed.dataKeys,
              xAxisLabel: transformed.xAxisLabel,
              yAxisLabel: transformed.yAxisLabel,
              referenceLines: transformed.referenceLines,
              gradients: transformed.gradients,
              alternativeViews: transformed.alternativeViews
            });
          }, 300);
        }

        // Add insights message
        setTimeout(() => {
          const insightsData = parsedResponse.insights === 'not_called' ? {} : (parsedResponse.insights || {});
          const vizInsights = parsedResponse.visualization?.insights || {};
          addConversationMessage('assistant-insights', 'Insights', {
            key_findings: insightsData.key_findings || vizInsights.key_findings || [],
            strategic_analysis: insightsData.strategic_analysis || [],
            recommendations: insightsData.recommendations || vizInsights.recommendations || []
          });
          setIsProcessingConversation(false);
        }, 400);
      } else {
        // Not a structured JSON response - display as plain text message
        console.log('[SUPERVISOR_STREAM_HANDLER] Plain text response, displaying as message:', finalText.substring(0, 100));

        if (currentMessageId) {
          // Update existing streaming message
          setConversation(prev => {
            const existingMsg = prev.find(msg => msg.id === currentMessageId);
            if (existingMsg) {
              return prev.map(msg =>
                msg.id === currentMessageId
                  ? { ...msg, content: finalText, isStreaming: false }
                  : msg
              );
            } else {
              console.warn('[SUPERVISOR_STREAM_HANDLER] supervisor_message received but message not found, creating it');
              const newMessage: ConversationMessage = {
                id: currentMessageId,
                type: 'assistant-streaming',
                content: finalText,
                timestamp: new Date(),
                isStreaming: false
              };
              return [...prev, newMessage];
            }
          });
        } else {
          // No existing message (no message_start event) - create new message directly
          console.log('[SUPERVISOR_STREAM_HANDLER] No current message ID, creating new message for plain text');
          const newMessageId = `msg-${Date.now()}-${Math.random()}`;
          const newMessage: ConversationMessage = {
            id: newMessageId,
            type: 'assistant-streaming',
            content: finalText,
            timestamp: new Date(),
            isStreaming: false
          };
          setConversation(prev => [...prev, newMessage]);
        }

        setIsProcessingConversation(false);
      }
      accumulatedStreamTextRef.current = '';
    } else if (event.event_type === 'final_response') {
      // IGNORED: final_response from backend is empty/unreliable
      // All data comes from supervisor_message (after supervisor_text_delta)
      console.log('[SUPERVISOR_STREAM_HANDLER] Ignoring final_response event - using supervisor_message instead');
      return;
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
      setSessionLogs([]); // Clear previous session logs for new query

      // Clear any existing timers
      clearConversationTimers();
      
      // Reset streaming refs for new query
      streamingMessageIdRef.current = null;
      accumulatedStreamTextRef.current = '';
      previousMessageIdsRef.current = [];
      finalMessageProcessedRef.current.clear();
      
      // Clear thinking messages for new query
      setThinkingMessages([]);
      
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
      await apiExecuteQuery({ 
        query: queryText, 
        sessionId: currentSessionId,
        onProgress: handlePipelineProgress,  // Track pipeline stages in conversation mode
        onSupervisorStream: handleSupervisorStream
      });
      
      // If we get a response with data, we can optionally display it
      // Mark processing as complete
      setIsProcessingConversation(false);
      
      // When stream completes, the last message in conversation is the final message
      // Ensure any streaming message is marked as complete
      const finalMessageId = streamingMessageIdRef.current;
      if (finalMessageId) {
        console.log('[SUPERVISOR_STREAM_HANDLER] Stream completed - marking last message as final:', finalMessageId);
        setConversation(prev => 
          prev.map(msg => 
            msg.id === finalMessageId 
              ? { ...msg, isStreaming: false }
              : msg
          )
        );
        // Clear the ref since this is the final message
        streamingMessageIdRef.current = null;
        accumulatedStreamTextRef.current = '';
      }
      
      // Clear thinking messages now that final message is displayed
      console.log('[SUPERVISOR_STREAM_HANDLER] Clearing thinking messages - final message displayed');
      setThinkingMessages([]);
      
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

  // @ts-ignore - Unused function, kept for potential future use
  const _handleLogsComplete = () => {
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

        // Mark all pipeline steps as completed when results arrive
        setSteps(prevSteps => prevSteps.map(step => ({ ...step, status: 'completed' as const })));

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
        setSessionLogs([]); // Clear previous session logs for new query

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
        await executeFaqById(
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

        // Mark all pipeline steps as completed when results arrive
        setSteps(prevSteps => prevSteps.map(step => ({ ...step, status: 'completed' as const })));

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

  // @ts-ignore - Unused function, kept for potential future use
  const _handleFaqConversationComplete = async (questionId: string, questionText: string) => {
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
            // Also pass KPIs from visualization for display
            const rawTableData = response.data.tableData || [];
            addConversationMessage('assistant-data', 'Data', {
              tableData: rawTableData,  // Full raw data for table display
              convertedData: conversationData,  // Converted format for summary view
              kpis: response.data.visualization?.kpis || []  // KPIs for summary display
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
            // Pass full insights structure with key_findings, strategic_analysis, recommendations
            const rawInsights = response.data.insights;
            const rawVizInsights = response.data.visualization?.insights;
            const insightsData = (typeof rawInsights === 'object' && !Array.isArray(rawInsights)) 
              ? rawInsights as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] }
              : {} as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] };
            const vizInsights = (typeof rawVizInsights === 'object' && !Array.isArray(rawVizInsights))
              ? rawVizInsights as { key_findings?: any[]; recommendations?: any[] }
              : {} as { key_findings?: any[]; recommendations?: any[] };
            addConversationMessage('assistant-insights', 'Insights', {
              key_findings: insightsData.key_findings || vizInsights.key_findings || [],
              strategic_analysis: insightsData.strategic_analysis || [],
              recommendations: insightsData.recommendations || vizInsights.recommendations || []
            });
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

  // Compute current stage name from steps state
  const currentActiveStage = getCurrentActiveStage(steps);
  const currentStageName = currentActiveStage ? getCurrentStageName(currentActiveStage) : null;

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

  // @ts-ignore - Unused variable, kept for potential future use
  const _currentStatus = getCurrentStatus();

  // Removed renderConversationMessage - now in ConversationView component
  // Removed renderConversationView - now using ConversationView component
  // Removed renderDashboardView - now using DashboardView component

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
      {viewMode === 'dashboard' ? (
        <DashboardView
          appState={appState}
          query={query}
          currentQuery={currentQuery}
          queryResult={queryResult}
          apiError={apiError}
          sessionLogs={sessionLogs}
          isAnimating={isAnimating}
          isViewingRecentQuery={isViewingRecentQuery}
          sessionKey={sessionKey}
          savedQueries={savedQueries}
          recentQueries={recentQueries}
          faqQueries={faqQueries}
          systemMetrics={systemMetrics}
          sessionMetrics={sessionMetrics}
          infrastructureSpend={infrastructureSpend}
          steps={steps}
          onQueryChange={setQuery}
          onQuerySubmit={handleQuerySubmit}
          onRetry={handleRetry}
          onFaqClick={handleFaqClick}
          onRecentQueryClick={handleRecentQueryClick}
          onSaveQuery={handleSaveQuery}
          onDeleteSavedQuery={handleDeleteSavedQuery}
          onPipelineProgress={handlePipelineProgress}
        />
      ) : (
        <ConversationView
          query={query}
          currentQuery={currentQuery}
          conversation={conversation}
          isProcessingConversation={isProcessingConversation}
          sessionLogs={sessionLogs}
          conversationSessionKey={conversationSessionKey}
          savedQueries={savedQueries}
          recentQueries={recentQueries}
          faqQueries={faqQueries}
          systemMetrics={systemMetrics}
          sessionMetrics={sessionMetrics}
          infrastructureSpend={infrastructureSpend}
          onQueryChange={setQuery}
          onQuerySubmit={handleQuerySubmit}
          onRetry={handleRetry}
          onFaqClick={handleFaqClick}
          onRecentQueryClick={handleRecentQueryClick}
          onDeleteSavedQuery={handleDeleteSavedQuery}
          onPipelineProgress={handlePipelineProgress}
          onSaveConversation={saveConversation}
          onClearConversation={clearConversation}
        />
      )}
    </div>
  );
}