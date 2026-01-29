import { useState, useEffect, useRef } from "react";
import { Header } from "./components/Header";
import { DashboardView } from "./components/DashboardView";
import { ConversationView, type ConversationMessage, type ConversationMessageType } from "./components/ConversationView";
import { Login } from "./components/Login";
import { RoleSelection } from "./components/RoleSelection";
import { Loader2, CheckCircle } from "lucide-react";
import { type ExecutionStep } from "./components/ExecutionStepper";
import { type LogEntry } from "./components/SessionTracing";
import { updateStepsSequentially, getCurrentActiveStage, getCurrentStageName, mapBackendStatus } from "./utils/pipelineProgress";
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
import { usePersistedSessionState } from "./hooks/usePersistedSessionState";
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
  type FinalResponseStreamEvent,
  type AgentThinkingEvent,
  type AgentThinkingCallback,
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

// Execution steps for pipeline visualization (7 stages matching backend)
const executionSteps: ExecutionStep[] = [
  { id: 'router', label: 'Router', status: 'pending' },
  { id: 'guardrails', label: 'Guardrails', status: 'pending' },
  { id: 'supervisor', label: 'Supervisor', status: 'pending' },
  { id: 'metadata', label: 'Metadata', status: 'pending' },
  { id: 'sql', label: 'SQL', status: 'pending' },
  { id: 'execution', label: 'Execution', status: 'pending' },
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

  const [viewMode, setViewMode] = usePersistedSessionState<ViewMode>(
    'quinsight-view-mode',
    'dashboard'
  );
  const [appState, setAppState] = useState<AppState>('empty');
  const [query, setQuery] = useState('');
  const [currentQuery, setCurrentQuery] = useState('');
  const [isAnimating, setIsAnimating] = useState(false);
  const [savedQueries, setSavedQueries] = useState<SavedQuery[]>([]);
  const [sessionKey, setSessionKey] = useState(0);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [sessionLogs, setSessionLogs] = useState<LogEntry[]>([]);
  const [currentThinking, setCurrentThinking] = useState<string>("");
  const [_isLoading, setIsLoading] = useState(false);
  // questionsAsked is now tracked in accumulatedSessionMetrics
  const [isViewingRecentQuery, setIsViewingRecentQuery] = useState(false);

  // Pipeline steps state for conversation mode (shared state used by callbacks)
  const [steps, setSteps] = useState<ExecutionStep[]>(executionSteps);
  const [_conversationSteps, setConversationSteps] = useState<ExecutionStep[]>(executionSteps);

  // Dashboard-specific state (isolated from conversation - never touched by conversation callbacks)
  // All persisted in sessionStorage to survive page refreshes
  const [dashboardAppState, setDashboardAppState] = usePersistedSessionState<AppState>(
    'quinsight-dashboard-app-state',
    'empty'
  );
  const [dashboardSteps, setDashboardSteps] = usePersistedSessionState<ExecutionStep[]>(
    'quinsight-dashboard-steps',
    executionSteps
  );
  const [dashboardCurrentQuery, setDashboardCurrentQuery] = usePersistedSessionState<string>(
    'quinsight-dashboard-current-query',
    ''
  );
  const [dashboardCurrentThinking, setDashboardCurrentThinking] = useState('');
  const [dashboardSessionLogs, setDashboardSessionLogs] = usePersistedSessionState<LogEntry[]>(
    'quinsight-dashboard-session-logs',
    []
  );
  // Convert Set to/from array for persistence (Set doesn't serialize to JSON)
  const [dashboardTriggeredStepIds, setDashboardTriggeredStepIds] = usePersistedSessionState<string[]>(
    'quinsight-dashboard-triggered-step-ids',
    []
  );
  
  // Create a Set from the array for use in callbacks
  const dashboardTriggeredStepIdsSet = useRef(new Set<string>(dashboardTriggeredStepIds));
  
  // Update the Set when array changes
  useEffect(() => {
    dashboardTriggeredStepIdsSet.current = new Set(dashboardTriggeredStepIds);
  }, [dashboardTriggeredStepIds]);

  // Ref to track dashboard app state (for use in callbacks to avoid stale closures)
  const dashboardAppStateRef = useRef<AppState>(dashboardAppState);

  // Dashboard tab states for progressive rendering
  // Each tab tracks: 'pending' (waiting) | 'processing' (blinking) | 'complete' (green)
  type TabStatus = 'pending' | 'processing' | 'complete';
  interface DashboardTabStates {
    query: { status: TabStatus; data: any };
    data: { status: TabStatus; data: any };
    visualization: { status: TabStatus; data: any };
    insights: { status: TabStatus; data: any };
  }
  const initialTabStates: DashboardTabStates = {
    query: { status: 'pending', data: null },
    data: { status: 'pending', data: null },
    visualization: { status: 'pending', data: null },
    insights: { status: 'pending', data: null }
  };
  const [dashboardTabStates, setDashboardTabStates] = usePersistedSessionState<DashboardTabStates>(
    'quinsight-dashboard-tab-states',
    initialTabStates
  );
  const [showDashboardOutputCard, setShowDashboardOutputCard] = usePersistedSessionState<boolean>(
    'quinsight-dashboard-show-output',
    false
  );
  // Ref to track rendered tools in dashboard mode (prevents duplicate renders)
  const dashboardRenderedToolsRef = useRef(new Set<string>());

  // Ref to track called tools in dashboard mode (for viz-only detection)
  const dashboardCalledToolsRef = useRef(new Set<string>());

  // Track which pipeline stages have been SEEN via pipeline_progress events in dashboard mode
  const seenDashboardPipelineStagesRef = useRef<Set<string>>(new Set());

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
      
      // Clear all persisted state from sessionStorage
      sessionStorage.removeItem('quinsight-conversation');
      sessionStorage.removeItem('quinsight-query-result');
      sessionStorage.removeItem('quinsight-view-mode');
      sessionStorage.removeItem('quinsight-dashboard-app-state');
      sessionStorage.removeItem('quinsight-dashboard-steps');
      sessionStorage.removeItem('quinsight-dashboard-current-query');
      sessionStorage.removeItem('quinsight-dashboard-session-logs');
      sessionStorage.removeItem('quinsight-dashboard-triggered-step-ids');
      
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
      
      // Clear all persisted state from sessionStorage
      sessionStorage.removeItem('quinsight-conversation');
      sessionStorage.removeItem('quinsight-query-result');
      sessionStorage.removeItem('quinsight-view-mode');
      sessionStorage.removeItem('quinsight-dashboard-app-state');
      sessionStorage.removeItem('quinsight-dashboard-steps');
      sessionStorage.removeItem('quinsight-dashboard-current-query');
      sessionStorage.removeItem('quinsight-dashboard-session-logs');
      sessionStorage.removeItem('quinsight-dashboard-triggered-step-ids');
      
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
  
  // Query result data from API (persisted in sessionStorage)
  const [queryResult, setQueryResult] = usePersistedSessionState<QueryResponse | null>(
    'quinsight-query-result',
    null
  );
  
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
  
  // Conversation mode state (persisted in sessionStorage)
  const [conversation, setConversation] = usePersistedSessionState<ConversationMessage[]>(
    'quinsight-conversation',
    []
  );
  const [isProcessingConversation, setIsProcessingConversation] = useState(false);
  const [pendingLockRelease, setPendingLockRelease] = useState<number | null>(null); // Query sequence waiting for lock release
  const [conversationSessionKey, _setConversationSessionKey] = useState(0);
  const [savedConversations, setSavedConversations] = useState<{id: string, title: string, messages: ConversationMessage[], timestamp: Date}[]>([]);
  const [_thinkingMessages, setThinkingMessages] = useState<ConversationMessage[]>([]); // Store intermediate thinking messages
  const [_isQueryFlow, setIsQueryFlow] = useState(false); // Track if current request is a query (not conversational)
  const [showPipelineProgress, setShowPipelineProgress] = useState(false); // Show pipeline progress for query flows
  
  // Use refs for streaming to avoid closure issues
  const streamingMessageIdRef = useRef<string | null>(null);
  const accumulatedStreamTextRef = useRef<string>('');
  const previousMessageIdsRef = useRef<string[]>([]); // Track all message IDs to identify intermediate messages
  const finalMessageProcessedRef = useRef<Set<string>>(new Set()); // Track which message IDs have received final supervisor_message

  // Track which tools have been rendered progressively (to prevent duplicates)
  const renderedToolsRef = useRef<Set<string>>(new Set());

  // Track which tools were CALLED via toolUse (to determine if final_response should be ignored)
  // If any tool was called, final_response should be ignored (data comes from toolResult)
  // Only use final_response for pure conversational responses (no tools called)
  const calledToolsRef = useRef<Set<string>>(new Set());

  // Track which pipeline stages have been SEEN via pipeline_progress events
  // This is used to detect viz-only requests: if we see "results" without "metadata/sql/execution",
  // it's a viz-only request and those stages should be marked as skipped
  const seenPipelineStagesRef = useRef<Set<string>>(new Set());

  // Track progressive FAQ/Saved Query messages in conversation mode (to prevent duplicates)
  // Reset when a new query starts.
  // Supervisor stream (tool_result, final_response, tool_execution_result) checks this ref and skips
  // adding query/data when already added via pipeline_progress for FAQ/Saved path.
  //
  // Summary table (FAQ/Saved duplicate fix):
  // | Scenario                          | Before fix              | After fix                | Impact   |
  // |-----------------------------------|--------------------------|--------------------------|----------|
  // | Conversation – regular query      | Query/data from stream   | Same                     | None     |
  // | Conversation – FAQ/Saved          | Query/data twice         | Query/data once          | Fixed    |
  // | Dashboard – any                   | Unchanged                | Unchanged                | None     |
  // | FAQ, pipeline never sends result | N/A                      | One set from stream      | Safe     |
  // | Ref reset / next query            | Reset on new query       | Same                     | None     |
  // | Viz / insights                    | From stream only         | Same                     | None     |
  const conversationProgressiveRef = useRef<{ queryAdded: boolean; dataAdded: boolean }>({ queryAdded: false, dataAdded: false });

  // Track query sequence to ignore stale responses from previous queries
  // This is incremented each time a new query starts
  const querySequenceRef = useRef<number>(0);

  // Track dashboard query sequence to ignore stale responses from previous queries (same as conversation mode)
  const dashboardQuerySequenceRef = useRef<number>(0);

  // Question queue for conversation mode - ensures questions are processed sequentially
  // This prevents race conditions where Q2 is sent before Q1's context is saved
  // Each queue item contains: { query: string, messageShown: boolean, skipSaveToRecent?: boolean, isFaq?: boolean, faqId?: string }
  const conversationQueueRef = useRef<Array<{ query: string; messageShown: boolean; skipSaveToRecent?: boolean; isFaq?: boolean; faqId?: string }>>([]);
  const isProcessingQueueRef = useRef<boolean>(false);
  // Track the current processing query (to show in conversation on first pipeline_progress)
  const currentProcessingQueryRef = useRef<string | null>(null);
  const currentQueryMessageShownRef = useRef<boolean>(false);
  // State for queue display (triggers re-render when queue changes) - shared between modes
  const [queuedQuestions, setQueuedQuestions] = useState<string[]>([]);

  // Dashboard queue refs - similar to conversation queue
  // Extended to support FAQ requests: { query: string, isFaq?: boolean, faqId?: string }
  const dashboardQueueRef = useRef<Array<{ query: string; isFaq?: boolean; faqId?: string }>>([]);
  const isDashboardProcessingQueueRef = useRef<boolean>(false);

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

  // Release lock after viz message is actually PAINTED on screen
  useEffect(() => {
    if (pendingLockRelease !== null) {
      // Check if viz message exists in conversation (in memory)
      const hasVizMessage = conversation.some(m => m.type === 'assistant-visualization');
      const hasInsightsMessage = conversation.some(m => m.type === 'assistant-insights');

      if (hasVizMessage && hasInsightsMessage) {
        // Wait for browser to actually PAINT the screen
        // Double requestAnimationFrame ensures the paint is complete
        // First RAF: scheduled before next paint
        // Second RAF: scheduled after the paint completes
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            // Verify this is still the current query (not a stale pending release)
            if (pendingLockRelease === querySequenceRef.current) {
              console.log('[LOCK_RELEASE] Viz and Insights PAINTED on screen - releasing lock for sequence:', pendingLockRelease);
              setIsProcessingConversation(false);
            } else {
              console.log('[LOCK_RELEASE] Stale pending release - sequence mismatch:', pendingLockRelease, 'vs current:', querySequenceRef.current);
            }
            setPendingLockRelease(null);
          });
        });
      }
    }
  }, [conversation, pendingLockRelease]);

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

  // Keep dashboardAppStateRef in sync with dashboardAppState (for use in callbacks to avoid stale closures)
  useEffect(() => {
    dashboardAppStateRef.current = dashboardAppState;
  }, [dashboardAppState]);

  // Track if we've already checked for reset on mount (prevents multiple resets)
  const hasCheckedResetOnMount = useRef(false);
  
  // Reset dashboard to home screen if query was running when page refreshed
  // (Can't resume a running query after refresh - SSE stream is lost)
  useEffect(() => {
    // Only check once on mount after persisted state is loaded
    if (!hasCheckedResetOnMount.current && viewMode === 'dashboard' && (dashboardAppState === 'tracing' || dashboardAppState === 'running')) {
      hasCheckedResetOnMount.current = true;
      // Reset to empty state if query was running
      setDashboardAppState('empty');
      setDashboardSteps(executionSteps.map(step => ({ ...step, status: 'pending' })));
      setDashboardTriggeredStepIds([]);
      setDashboardSessionLogs([]);
      setDashboardCurrentThinking('');
      // Keep queryResult if it exists (completed queries should still show results)
    }
  }, [viewMode, dashboardAppState]); // Include dependencies so it runs when state is loaded

  // Restore dashboard appState when queryResult is loaded from sessionStorage
  useEffect(() => {
    if (queryResult && viewMode === 'dashboard' && dashboardAppState === 'empty') {
      // If we have queryResult but appState is empty, restore to results state
      setDashboardAppState('results');
    }
  }, [queryResult, viewMode, dashboardAppState, setDashboardAppState]);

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
    // Reset dashboard-specific state
    setDashboardAppState('empty');
    setIsViewingRecentQuery(false);
    setQueryResult(null);
    setQuery('');
    setDashboardCurrentQuery('');
    setDashboardSteps(executionSteps.map(step => ({ ...step, status: 'pending' })));
    setDashboardTriggeredStepIds([]);
    setApiError(null);
    setDashboardSessionLogs([]);
    setDashboardCurrentThinking('');
    // Reset output card and tab states to show welcome screen
    setShowDashboardOutputCard(false);
    setDashboardTabStates(initialTabStates);
    dashboardRenderedToolsRef.current.clear();
    dashboardCalledToolsRef.current.clear();
    seenDashboardPipelineStagesRef.current.clear();
  };

  const resetDashboardSteps = () => {
    setDashboardSteps(executionSteps.map(step => ({ ...step, status: 'pending' })));
    setDashboardTriggeredStepIds([]); // Reset triggered steps for new query
  };

  // Handle pipeline progress events from backend
  const handlePipelineProgress: PipelineProgressCallback = (progress: PipelineProgressEvent) => {
    console.log('Pipeline progress received:', progress);

    // Track this stage as seen (for viz-only detection)
    seenPipelineStagesRef.current.add(progress.stage);
    console.log('[PIPELINE] Seen stages:', Array.from(seenPipelineStagesRef.current));

    // Show queued user message on first pipeline event (router starting)
    // This creates the illusion that processing just started
    if (viewMode === 'conversation' &&
        currentProcessingQueryRef.current &&
        !currentQueryMessageShownRef.current &&
        progress.stage === 'router') {
      addConversationMessage('user', currentProcessingQueryRef.current);
      currentQueryMessageShownRef.current = true;
      console.log(`[QUEUE] Showing user message on pipeline start: "${currentProcessingQueryRef.current.substring(0, 50)}..."`);
    }

    // Detect query vs conversational flow from the router event
    // Show pipeline only when router confirms it's a query flow (Non-FAQ or FAQ path)
    if (progress.stage === 'router' && progress.status === 'completed') {
      const messageText = progress.message?.toLowerCase() || '';
      // Query flows contain "non-faq" or "faq" in the routing message
      const isQueryFlow = messageText.includes('non-faq') || messageText.includes('faq');

      console.log('[PIPELINE_PROGRESS] Router detected, isQueryFlow:', isQueryFlow, 'message:', progress.message);

      // Show pipeline only for query flows
      if (isQueryFlow) {
        setIsQueryFlow(true);
        setShowPipelineProgress(true);
      }
      // For conversational flows, pipeline stays hidden (default state)
    }

    // Detect viz-only request from pipeline progress patterns:
    // If we're processing "results" stage and we've NEVER seen "metadata", "sql", or "execution",
    // it means those stages were skipped (viz-only request)
    const seenStages = seenPipelineStagesRef.current;
    const isVizOnlyRequest = progress.stage === 'results' &&
                              !seenStages.has('metadata') &&
                              !seenStages.has('sql') &&
                              !seenStages.has('execution');

    if (isVizOnlyRequest) {
      console.log('[PIPELINE] Detected viz-only request at results stage - marking metadata/sql/execution as skipped');
    }

    // Update steps sequentially (forward-only progression)
    // For viz-only requests, ensure skipped stages are marked correctly
    setSteps(prevSteps => {
      if (isVizOnlyRequest) {
        // For viz-only: mark metadata/sql/execution as skipped, update other stages normally
        return prevSteps.map(step => {
          if (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution') {
            return { ...step, status: 'skipped' as const };
          }
          if (step.id === progress.stage) {
            return { ...step, status: mapBackendStatus(progress.status) };
          }
          // For stages before current, mark as completed (except skipped ones)
          const stageOrder = ['router', 'guardrails', 'supervisor', 'metadata', 'sql', 'execution', 'results'];
          const currentIndex = stageOrder.indexOf(progress.stage);
          const stepIndex = stageOrder.indexOf(step.id);
          if (stepIndex < currentIndex && step.status !== 'skipped' && step.status !== 'completed') {
            return { ...step, status: 'completed' as const };
          }
          return step;
        });
      }
      const updated = updateStepsSequentially(prevSteps, progress);
      console.log('Updated steps:', updated.map((s: ExecutionStep) => `${s.id}:${s.status}`).join(', '));
      return updated;
    });

    // Also update conversation steps if in conversation mode
    if (viewMode === 'conversation') {
      setConversationSteps(prevSteps => {
        if (isVizOnlyRequest) {
          return prevSteps.map(step => {
            if (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution') {
              return { ...step, status: 'skipped' as const };
            }
            if (step.id === progress.stage) {
              return { ...step, status: mapBackendStatus(progress.status) };
            }
            const stageOrder = ['router', 'guardrails', 'supervisor', 'metadata', 'sql', 'execution', 'results'];
            const currentIndex = stageOrder.indexOf(progress.stage);
            const stepIndex = stageOrder.indexOf(step.id);
            if (stepIndex < currentIndex && step.status !== 'skipped' && step.status !== 'completed') {
              return { ...step, status: 'completed' as const };
            }
            return step;
          });
        }
        return updateStepsSequentially(prevSteps, progress);
      });
    }

    // NOTE: Don't set thinking from pipeline progress messages here
    // The actual reasoning content comes from agent_thinking events (handleAgentThinking)
    // which extracts reasoningContent.reasoningText.text from supervisor_message events
    // Pipeline progress messages are already shown in the session logs below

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
        const stageOrder = ['router', 'guardrails', 'supervisor', 'metadata', 'sql', 'execution', 'results'];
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

    // === FAQ/Saved Query Progressive Rendering for Conversation Mode ===
    // For FAQ and Saved Query paths, query and data come via pipeline_progress.result
    // This enables early rendering of Query and Data messages in conversation mode

    // Handle SQL stage completed with query in result (FAQ/Saved Query path)
    if (viewMode === 'conversation' &&
        progress.stage === 'sql' &&
        progress.status === 'completed' &&
        progress.result?.query &&
        !conversationProgressiveRef.current.queryAdded) {
      const sqlQuery = progress.result.query;
      console.log('[CONVERSATION_PIPELINE_PROGRESS] FAQ/Saved Query: SQL query received via pipeline_progress:', sqlQuery.substring(0, 100));

      // Mark as added to prevent duplicates
      conversationProgressiveRef.current.queryAdded = true;

      // Add Query message to conversation
      addConversationMessage('assistant-query', 'Query', { sql: sqlQuery });
    }

    // Handle Execution stage completed with data in result (FAQ/Saved Query path)
    if (viewMode === 'conversation' &&
        progress.stage === 'execution' &&
        progress.status === 'completed' &&
        progress.result?.data &&
        !conversationProgressiveRef.current.dataAdded) {
      const tableData = Array.isArray(progress.result.data) ? progress.result.data : [];
      console.log('[CONVERSATION_PIPELINE_PROGRESS] FAQ/Saved Query: Data received via pipeline_progress:', tableData.length, 'rows');

      // Mark as added to prevent duplicates
      conversationProgressiveRef.current.dataAdded = true;

      // Add Data message to conversation
      addConversationMessage('assistant-data', 'Data', {
        tableData: tableData,
        convertedData: [],  // Will be populated by final response if needed
        kpis: []  // Will be populated by final response
      });
    }
  };

  // Handle agent thinking events from backend - surfaces AI reasoning to the UI
  const handleAgentThinking: AgentThinkingCallback = (event: AgentThinkingEvent) => {
    console.log('[AGENT_THINKING] Received thinking event:', event);

    // Set the current thinking message (replaces previous, no stacking)
    const thinkingData = event.data;
    setCurrentThinking(thinkingData.thinking);
  };

  // Dashboard-specific pipeline progress handler (updates dashboard-isolated state)
  const handleDashboardPipelineProgress: PipelineProgressCallback = (progress: PipelineProgressEvent) => {
    console.log('[DASHBOARD_PIPELINE_PROGRESS] Progress received:', progress);

    // Track this stage as seen (for viz-only detection)
    seenDashboardPipelineStagesRef.current.add(progress.stage);
    console.log('[DASHBOARD_PIPELINE] Seen stages:', Array.from(seenDashboardPipelineStagesRef.current));

    // Detect viz-only request from pipeline progress patterns:
    // If we're processing "results" stage and we've NEVER seen "metadata", "sql", or "execution",
    // it means those stages were skipped (viz-only request)
    const seenStages = seenDashboardPipelineStagesRef.current;
    const isVizOnlyRequest = progress.stage === 'results' &&
                              !seenStages.has('metadata') &&
                              !seenStages.has('sql') &&
                              !seenStages.has('execution');

    if (isVizOnlyRequest) {
      console.log('[DASHBOARD_PIPELINE] Detected viz-only request at results stage - marking metadata/sql/execution as skipped');
    }

    // Update dashboard steps sequentially
    // For viz-only requests, ensure skipped stages are marked correctly
    setDashboardSteps(prevSteps => {
      if (isVizOnlyRequest) {
        // For viz-only: mark metadata/sql/execution as skipped, update other stages normally
        return prevSteps.map(step => {
          if (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution') {
            return { ...step, status: 'skipped' as const };
          }
          if (step.id === progress.stage) {
            return { ...step, status: mapBackendStatus(progress.status) };
          }
          // For stages before current, mark as completed (except skipped ones)
          const stageOrder = ['router', 'guardrails', 'supervisor', 'metadata', 'sql', 'execution', 'results'];
          const currentIndex = stageOrder.indexOf(progress.stage);
          const stepIndex = stageOrder.indexOf(step.id);
          if (stepIndex < currentIndex && step.status !== 'skipped' && step.status !== 'completed') {
            return { ...step, status: 'completed' as const };
          }
          return step;
        });
      }
      const updated = updateStepsSequentially(prevSteps, progress);
      return updated;
    });

    // Update dashboard session logs
    setDashboardSessionLogs(prevLogs => {
      const logId = `log_${progress.stage}`;
      const existingLogIndex = prevLogs.findIndex(log => log.id === logId);
      const existingLog = existingLogIndex >= 0 ? prevLogs[existingLogIndex] : null;

      let logStatus: 'running' | 'completed' | 'pending' = 'pending';
      if (progress.status === 'in_progress') {
        logStatus = 'running';
      } else if (progress.status === 'completed' || progress.status === 'skipped') {
        logStatus = 'completed';
      } else if (progress.status === 'error') {
        logStatus = 'completed';
      }

      const now = new Date();
      let duration: number | undefined;
      let logTimestamp = now;

      if (existingLog) {
        logTimestamp = existingLog.timestamp;
        if (logStatus === 'completed') {
          const calculatedDuration = (now.getTime() - logTimestamp.getTime()) / 1000;
          duration = calculatedDuration > 0 ? calculatedDuration : 0.001;
        }
      } else if (logStatus === 'completed') {
        if (prevLogs.length > 0) {
          const mostRecentLog = prevLogs[prevLogs.length - 1];
          const timeSincePrevious = (now.getTime() - mostRecentLog.timestamp.getTime()) / 1000;
          duration = timeSincePrevious > 0 ? timeSincePrevious : 0.001;
        } else {
          duration = 0.001;
        }
      }

      if (logStatus === 'completed' && (!duration || duration <= 0)) {
        duration = 0.001;
      }

      const newLog: LogEntry = {
        id: logId,
        message: progress.message,
        status: logStatus,
        timestamp: logTimestamp,
        duration: logStatus === 'completed' ? duration : undefined
      };

      if (existingLogIndex >= 0) {
        const updated = [...prevLogs];
        updated[existingLogIndex] = newLog;
        return updated;
      } else {
        const stageOrder = ['router', 'guardrails', 'supervisor', 'metadata', 'sql', 'execution', 'results'];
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
          return [...prevLogs, newLog];
        }
      }
    });

    // Update dashboard app state to 'running' (use ref to avoid stale closure)
    const currentDashboardState = dashboardAppStateRef.current;
    if (currentDashboardState === 'tracing' || currentDashboardState === 'empty') {
      setDashboardAppState('running');
    }

    // Track triggered step IDs (persists in parent, survives view mode switches)
    setDashboardTriggeredStepIds(prev => {
      if (!prev.includes(progress.stage)) {
        return [...prev, progress.stage];
      }
      return prev;
    });

    // === FAQ/Saved Query Progressive Rendering ===
    // For FAQ and Saved Query paths, query and data come via pipeline_progress.result
    // (not via supervisor_message.toolResult like Non-FAQ path)
    // This enables early rendering of Query and Data tabs for FAQ/Saved Query

    // Handle SQL stage completed with query in result (FAQ/Saved Query path)
    if (progress.stage === 'sql' && progress.status === 'completed' && progress.result?.query) {
      const sqlQuery = progress.result.query;
      console.log('[DASHBOARD_PIPELINE_PROGRESS] FAQ/Saved Query: SQL query received via pipeline_progress:', sqlQuery.substring(0, 100));

      // Only update if query tab is not already complete (avoid overwriting Non-FAQ toolResult)
      setDashboardTabStates(prev => {
        if (prev.query.status !== 'complete') {
          return {
            ...prev,
            query: { status: 'complete', data: sqlQuery }
          };
        }
        return prev;
      });

      // Update queryResult with SQL query (only if not already set)
      setQueryResult(prev => {
        if (!prev?.data?.sqlQuery) {
          return {
            success: true,
            data: {
              ...prev?.data,
              sqlQuery: sqlQuery,
              tableData: prev?.data?.tableData || [],
              summary: prev?.data?.summary || {}
            }
          };
        }
        return prev;
      });
    }

    // Handle Execution stage completed with data in result (FAQ/Saved Query path)
    if (progress.stage === 'execution' && progress.status === 'completed' && progress.result?.data) {
      const tableData = Array.isArray(progress.result.data) ? progress.result.data : [];
      console.log('[DASHBOARD_PIPELINE_PROGRESS] FAQ/Saved Query: Data received via pipeline_progress:', tableData.length, 'rows');

      // Only update if data tab is not already complete (avoid overwriting Non-FAQ toolResult)
      setDashboardTabStates(prev => {
        if (prev.data.status !== 'complete') {
          return {
            ...prev,
            data: { status: 'complete', data: tableData }
          };
        }
        return prev;
      });

      // Update queryResult with table data (only if not already set)
      setQueryResult(prev => {
        if (!prev?.data?.tableData?.length) {
          return {
            success: true,
            data: {
              ...prev?.data,
              sqlQuery: prev?.data?.sqlQuery || '',
              tableData: tableData,
              summary: prev?.data?.summary || {}
            }
          };
        }
        return prev;
      });
    }
  };

  // Dashboard-specific agent thinking handler
  const handleDashboardAgentThinking: AgentThinkingCallback = (event: AgentThinkingEvent) => {
    console.log('[DASHBOARD_AGENT_THINKING] Received thinking event:', event);
    const thinkingData = event.data;
    setDashboardCurrentThinking(thinkingData.thinking);
  };

  // Dashboard-specific supervisor stream handler for progressive rendering
  const handleDashboardSupervisorStream = (event: SupervisorStreamEvent, querySequence?: number) => {
    // Check if this event belongs to the current query (sequence check) - prevents stale results from Q1 appearing in Q2
    if (querySequence !== undefined && querySequence !== dashboardQuerySequenceRef.current) {
      console.log('[DASHBOARD_SUPERVISOR_STREAM] Ignoring stale event from query', querySequence, '- current is', dashboardQuerySequenceRef.current);
      return;
    }

    console.log('[DASHBOARD_SUPERVISOR_STREAM] Event received:', event.event_type, 'sequence:', querySequence);

    if (event.event_type === 'supervisor_message') {
      const messageEvent = event as SupervisorMessageEvent;
      const contentItem = messageEvent.data.content[0];

      // Handle toolUse - update tab to 'processing' (blinking)
      if (contentItem?.toolUse) {
        const toolName = contentItem.toolUse.name;
        console.log('[DASHBOARD_SUPERVISOR_STREAM] Tool called:', toolName);

        // Track that this tool was called
        dashboardCalledToolsRef.current.add(toolName);

        // Check if this is a viz-only request (viz called without query_exec)
        // If so, immediately mark metadata/sql/execution as skipped
        const isVizOnlyRequest = toolName === 'visualization_agent_tool' &&
                                  !dashboardCalledToolsRef.current.has('query_exec_agent_tool');

        if (isVizOnlyRequest) {
          console.log('[DASHBOARD_SUPERVISOR_STREAM] Viz-only request - marking metadata/sql/execution as skipped immediately');
          setDashboardSteps(prevSteps => prevSteps.map(step => {
            if (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution') {
              return { ...step, status: 'skipped' as const };
            }
            if (step.id === 'results') {
              return { ...step, status: 'running' as const };
            }
            return step;
          }));
        }

        // Set appropriate tabs to processing based on which tool is running
        if (toolName === 'query_exec_agent_tool') {
          setDashboardTabStates(prev => ({
            ...prev,
            query: { ...prev.query, status: 'processing' },
            data: { ...prev.data, status: 'processing' }
          }));
        } else if (toolName === 'visualization_agent_tool') {
          setDashboardTabStates(prev => ({
            ...prev,
            visualization: { ...prev.visualization, status: 'processing' },
            insights: { ...prev.insights, status: 'processing' }
          }));
        }
        return;
      }

      // Handle toolResult - parse and update tab data progressively
      if (contentItem?.toolResult) {
        const toolResult = contentItem.toolResult;
        const status = toolResult.status;

        if (status === 'success') {
          try {
            const resultContent = toolResult.content;
            if (resultContent && Array.isArray(resultContent) && resultContent[0]?.text) {
              const resultText = resultContent[0].text;
              const toolOutput = JSON.parse(resultText);
              const agentName = toolOutput._agent_metrics?.agent_name;

              console.log('[DASHBOARD_PROGRESSIVE] Tool completed:', agentName, {
                hasQuery: !!toolOutput.query,
                hasData: !!toolOutput.data,
                hasVisualization: !!toolOutput.visualization
              });

              // Handle queryexec agent result
              if (agentName === 'queryexec' && !dashboardRenderedToolsRef.current.has('queryexec')) {
                dashboardRenderedToolsRef.current.add('queryexec');

                const dataArray = Array.isArray(toolOutput.data) ? toolOutput.data : [];
                console.log('[DASHBOARD_PROGRESSIVE] Rendering query and data:', dataArray.length, 'rows');

                // Update queryResult with partial data (query + data)
                setQueryResult(prev => ({
                  success: true,
                  data: {
                    ...prev?.data,
                    sqlQuery: toolOutput.query || '',
                    tableData: dataArray,
                    summary: prev?.data?.summary || {}
                  }
                }));

                // Mark query and data tabs as complete
                setDashboardTabStates(prev => ({
                  ...prev,
                  query: { status: 'complete', data: toolOutput.query || '' },
                  data: { status: 'complete', data: dataArray }
                }));

                // Update pipeline steps
                setDashboardSteps(prevSteps => prevSteps.map(step =>
                  step.id === 'sql' || step.id === 'execution'
                    ? { ...step, status: 'completed' as const }
                    : step
                ));
              }

              // Handle viz agent result
              if (agentName === 'viz' && !dashboardRenderedToolsRef.current.has('viz')) {
                // If query_exec was NOT seen, wait for final_response to populate dashboard
                // This ensures we have complete data (query + data + viz) from final_response
                // when only the viz tool is called (e.g., visualization change requests)
                if (!dashboardRenderedToolsRef.current.has('queryexec')) {
                  console.log('[DASHBOARD_PROGRESSIVE] Skipping viz rendering - query_exec not seen, waiting for final_response');
                  return;
                }

                dashboardRenderedToolsRef.current.add('viz');

                const viz = toolOutput.visualization || {};
                console.log('[DASHBOARD_PROGRESSIVE] Rendering visualization and insights', {
                  hasChart: !!viz.chart,
                  hasVisualization: !!viz.visualization,
                  hasInsights: !!viz.insights,
                  chartType: viz.chart?.type || viz.visualization?.type
                });

                // Transform visualization
                const transformed = viz.chart || viz.visualization ? transformVisualization(viz) : null;
                
                // Extract xAxisKey and yAxisKey from chart_data (needed for horizontal bar charts)
                const chartDataObj = viz.chart?.chart_data || viz.visualization?.chart_data;
                const xAxisKey = chartDataObj?.xAxisKey;
                const yAxisKey = chartDataObj?.yAxisKey;

                // Update queryResult with visualization data
                // ResultsStack expects: apiData.visualization.visualization OR apiData.visualization.chart
                // And apiData.insights at root level
                setQueryResult(prev => {
                  if (!prev) {
                    return {
                      success: true,
                      data: {
                        sqlQuery: '',
                        tableData: [],
                        summary: {},
                        visualization: {
                          status: viz.status || 'complete',
                          kpis: viz.kpis || [],
                          data: viz.data,
                          // Store chart data in both 'visualization' and 'chart' properties for compatibility
                          visualization: transformed ? {
                            type: transformed.chartType,
                            title: transformed.title,
                            chart_data: {
                              data: transformed.chartData,
                              dataKeys: transformed.dataKeys,
                              xAxisKey: xAxisKey,
                              yAxisKey: yAxisKey,
                              xAxisLabel: transformed.xAxisLabel,
                              yAxisLabel: transformed.yAxisLabel
                            },
                            referenceLines: transformed.referenceLines,
                            gradients: transformed.gradients,
                            config: transformed.config
                          } : undefined,
                          chart: transformed ? {
                            type: transformed.chartType,
                            title: transformed.title,
                            chart_data: {
                              data: transformed.chartData,
                              dataKeys: transformed.dataKeys,
                              xAxisKey: xAxisKey,
                              yAxisKey: yAxisKey,
                              xAxisLabel: transformed.xAxisLabel,
                              yAxisLabel: transformed.yAxisLabel
                            },
                            referenceLines: transformed.referenceLines,
                            gradients: transformed.gradients,
                            config: transformed.config
                          } : undefined,
                          insights: viz.insights || {},
                          metadata: viz.metadata
                        },
                        // Store insights at root level (ResultsStack checks both locations)
                        insights: viz.insights || {}
                      }
                    };
                  }
                  return {
                    ...prev,
                    data: {
                      ...prev.data,
                      visualization: {
                        status: viz.status || 'complete',
                        kpis: viz.kpis || [],
                        data: viz.data,
                        // Store chart data in both 'visualization' and 'chart' properties for compatibility
                        visualization: transformed ? {
                          type: transformed.chartType,
                          title: transformed.title,
                          chart_data: {
                            data: transformed.chartData,
                            dataKeys: transformed.dataKeys,
                            xAxisKey: xAxisKey,
                            yAxisKey: yAxisKey,
                            xAxisLabel: transformed.xAxisLabel,
                            yAxisLabel: transformed.yAxisLabel
                          },
                          referenceLines: transformed.referenceLines,
                          gradients: transformed.gradients,
                          config: transformed.config
                        } : undefined,
                        chart: transformed ? {
                          type: transformed.chartType,
                          title: transformed.title,
                          chart_data: {
                            data: transformed.chartData,
                            dataKeys: transformed.dataKeys,
                            xAxisKey: xAxisKey,
                            yAxisKey: yAxisKey,
                            xAxisLabel: transformed.xAxisLabel,
                            yAxisLabel: transformed.yAxisLabel
                          },
                          referenceLines: transformed.referenceLines,
                          gradients: transformed.gradients,
                          config: transformed.config
                        } : undefined,
                        insights: viz.insights || {},
                        metadata: viz.metadata
                      },
                      // Store insights at root level (ResultsStack checks both locations)
                      insights: viz.insights || prev.data?.insights
                    }
                  };
                });

                // Check if insights actually exist before marking as complete
                const insightsData = viz.insights || {};
                const hasRealInsights = 
                  (insightsData.key_findings && Array.isArray(insightsData.key_findings) && insightsData.key_findings.length > 0) ||
                  (insightsData.strategic_analysis && Array.isArray(insightsData.strategic_analysis) && insightsData.strategic_analysis.length > 0) ||
                  (insightsData.recommendations && Array.isArray(insightsData.recommendations) && insightsData.recommendations.length > 0);

                // Mark visualization tab as complete (always complete when viz agent finishes)
                // Only mark insights tab as complete if real insights exist
                setDashboardTabStates(prev => ({
                  ...prev,
                  visualization: { status: 'complete', data: transformed },
                  insights: { 
                    status: hasRealInsights ? 'complete' : 'processing', 
                    data: insightsData 
                  }
                }));

                // Update pipeline steps
                setDashboardSteps(prevSteps => prevSteps.map(step =>
                  step.id === 'results' ? { ...step, status: 'completed' as const } : step
                ));

                // All done - transition to results state
                setDashboardAppState('results');
                setIsAnimating(false);
                setDashboardCurrentThinking('');
              }

              // Metadata agent - just mark as processed
              if (agentName === 'metadata') {
                dashboardRenderedToolsRef.current.add('metadata');
                console.log('[DASHBOARD_PROGRESSIVE] Metadata completed');
              }
            }
          } catch (parseError) {
            console.error('[DASHBOARD_PROGRESSIVE] Failed to parse tool result:', parseError);
          }
        }
        return;
      }
    } else if (event.event_type === 'final_response') {
      // Handle final_response event for dashboard mode - update insights if they weren't in streamed response
      const finalEvent = event as FinalResponseStreamEvent;
      const responseData = finalEvent.data;

      console.log('[DASHBOARD_FINAL_RESPONSE] Processing final_response event:', {
        hasQuery: !!responseData.query && responseData.query !== 'not_called',
        hasData: !!responseData.data && responseData.data !== 'not_called',
        hasVisualization: !!responseData.visualization,
        hasInsights: !!responseData.insights,
        queryexecSeen: dashboardRenderedToolsRef.current.has('queryexec')
      });

      // If query_exec was NOT seen, populate query and data from final_response
      // This happens when only viz tool is called (e.g., visualization change requests)
      if (!dashboardRenderedToolsRef.current.has('queryexec')) {
        const queryValue = (responseData.query && responseData.query !== 'not_called')
          ? responseData.query
          : '';
        const dataArray = (responseData.data && responseData.data !== 'not_called' && Array.isArray(responseData.data))
          ? responseData.data
          : [];

        console.log('[DASHBOARD_FINAL_RESPONSE] Populating query and data from final_response (query_exec not seen):', {
          queryLength: queryValue.length,
          dataRows: dataArray.length
        });

        // Update queryResult with query and data from final_response
        setQueryResult(prev => ({
          success: true,
          data: {
            ...prev?.data,
            sqlQuery: queryValue,
            tableData: dataArray,
            summary: prev?.data?.summary || {}
          }
        }));

        // Mark query and data tabs as complete
        setDashboardTabStates(prev => ({
          ...prev,
          query: { status: 'complete', data: queryValue },
          data: { status: 'complete', data: dataArray }
        }));

        // Mark queryexec as rendered so we don't process it again
        dashboardRenderedToolsRef.current.add('queryexec');
      }

      // Check if we have insights in final_response that weren't in the streamed response
      if (responseData.insights && typeof responseData.insights === 'object' && responseData.insights !== 'not_called') {
        const finalInsights = responseData.insights;
        const hasRealInsights = 
          (finalInsights.key_findings && Array.isArray(finalInsights.key_findings) && finalInsights.key_findings.length > 0) ||
          (finalInsights.strategic_analysis && Array.isArray(finalInsights.strategic_analysis) && finalInsights.strategic_analysis.length > 0) ||
          (finalInsights.recommendations && Array.isArray(finalInsights.recommendations) && finalInsights.recommendations.length > 0);

        // Only update if we have real insights
        if (hasRealInsights) {
          console.log('[DASHBOARD_FINAL_RESPONSE] Updating insights from final_response');
          
          // Update queryResult with insights from final_response
          setQueryResult(prev => {
            if (!prev) return prev;
            return {
              ...prev,
              data: {
                ...prev.data,
                insights: finalInsights,
                // Also update visualization.insights if it exists
                visualization: prev.data?.visualization ? {
                  ...prev.data.visualization,
                  insights: finalInsights
                } : undefined
              }
            };
          });

          // Mark insights tab as complete now that we have real insights
          setDashboardTabStates(prev => ({
            ...prev,
            insights: { status: 'complete', data: finalInsights }
          }));
        }
      }

      // Also update visualization if it's in final_response and wasn't in streamed response
      if (responseData.visualization && 
          typeof responseData.visualization === 'object' && 
          responseData.visualization !== 'not_called' &&
          !dashboardRenderedToolsRef.current.has('viz')) {
        console.log('[DASHBOARD_FINAL_RESPONSE] Updating visualization from final_response');
        const viz = responseData.visualization;
        const transformed = transformVisualization(viz);
        
        // Extract xAxisKey and yAxisKey from chart_data
        const chartDataObj = viz.chart?.chart_data || viz.visualization?.chart_data;
        const xAxisKey = chartDataObj?.xAxisKey;
        const yAxisKey = chartDataObj?.yAxisKey;

        setQueryResult(prev => {
          if (!prev) {
            return {
              success: true,
              data: {
                sqlQuery: '',
                tableData: [],
                summary: {},
                visualization: {
                  status: viz.status || 'complete',
                  kpis: viz.kpis || [],
                  data: viz.data,
                  visualization: transformed ? {
                    type: transformed.chartType,
                    title: transformed.title,
                    chart_data: {
                      data: transformed.chartData,
                      dataKeys: transformed.dataKeys,
                      xAxisKey: xAxisKey,
                      yAxisKey: yAxisKey,
                      xAxisLabel: transformed.xAxisLabel,
                      yAxisLabel: transformed.yAxisLabel
                    },
                    referenceLines: transformed.referenceLines,
                    gradients: transformed.gradients,
                    config: transformed.config
                  } : undefined,
                  chart: transformed ? {
                    type: transformed.chartType,
                    title: transformed.title,
                    chart_data: {
                      data: transformed.chartData,
                      dataKeys: transformed.dataKeys,
                      xAxisKey: xAxisKey,
                      yAxisKey: yAxisKey,
                      xAxisLabel: transformed.xAxisLabel,
                      yAxisLabel: transformed.yAxisLabel
                    },
                    referenceLines: transformed.referenceLines,
                    gradients: transformed.gradients,
                    config: transformed.config
                  } : undefined,
                  insights: viz.insights || responseData.insights || {},
                  metadata: viz.metadata
                },
                insights: responseData.insights || viz.insights || {}
              }
            };
          }
          return {
            ...prev,
            data: {
              ...prev.data,
              visualization: {
                status: viz.status || 'complete',
                kpis: viz.kpis || [],
                data: viz.data,
                visualization: transformed ? {
                  type: transformed.chartType,
                  title: transformed.title,
                  chart_data: {
                    data: transformed.chartData,
                    dataKeys: transformed.dataKeys,
                    xAxisKey: xAxisKey,
                    yAxisKey: yAxisKey,
                    xAxisLabel: transformed.xAxisLabel,
                    yAxisLabel: transformed.yAxisLabel
                  },
                  referenceLines: transformed.referenceLines,
                  gradients: transformed.gradients,
                  config: transformed.config
                } : undefined,
                chart: transformed ? {
                  type: transformed.chartType,
                  title: transformed.title,
                  chart_data: {
                    data: transformed.chartData,
                    dataKeys: transformed.dataKeys,
                    xAxisKey: xAxisKey,
                    yAxisKey: yAxisKey,
                    xAxisLabel: transformed.xAxisLabel,
                    yAxisLabel: transformed.yAxisLabel
                  },
                  referenceLines: transformed.referenceLines,
                  gradients: transformed.gradients,
                  config: transformed.config
                } : undefined,
                insights: viz.insights || responseData.insights || prev.data?.visualization?.insights,
                metadata: viz.metadata
              },
              insights: responseData.insights || viz.insights || prev.data?.insights
            }
          };
        });

        const insightsData = viz.insights || responseData.insights || {};
        const hasRealInsights = 
          (insightsData.key_findings && Array.isArray(insightsData.key_findings) && insightsData.key_findings.length > 0) ||
          (insightsData.strategic_analysis && Array.isArray(insightsData.strategic_analysis) && insightsData.strategic_analysis.length > 0) ||
          (insightsData.recommendations && Array.isArray(insightsData.recommendations) && insightsData.recommendations.length > 0);

        setDashboardTabStates(prev => ({
          ...prev,
          visualization: { status: 'complete', data: transformed },
          insights: {
            status: hasRealInsights ? 'complete' : 'processing',
            data: insightsData
          }
        }));

        dashboardRenderedToolsRef.current.add('viz');

        // Update pipeline steps to completed
        setDashboardSteps(prevSteps => prevSteps.map(step =>
          step.id === 'sql' || step.id === 'execution' || step.id === 'results'
            ? { ...step, status: 'completed' as const }
            : step
        ));

        // Transition to results state
        setDashboardAppState('results');
        setIsAnimating(false);
        setDashboardCurrentThinking('');

        console.log('[DASHBOARD_FINAL_RESPONSE] Dashboard populated from final_response, transitioning to results');
      }

      // No-data case: query_exec ran but viz was not called (e.g. rows_returned: 0).
      // Mark visualization and insights tabs complete (green) with "No insights", and complete pipeline.
      if (dashboardRenderedToolsRef.current.has('queryexec') && !dashboardRenderedToolsRef.current.has('viz')) {
        console.log('[DASHBOARD_FINAL_RESPONSE] Query executed but viz not called (no data) - marking viz/insights complete and results step done');
        setDashboardTabStates(prev => ({
          ...prev,
          visualization: { status: 'complete', data: null },
          insights: { status: 'complete', data: {} }
        }));
        setDashboardSteps(prevSteps => prevSteps.map(step =>
          step.id === 'results' ? { ...step, status: 'completed' as const } : step
        ));
        setDashboardAppState('results');
        setIsAnimating(false);
        setDashboardCurrentThinking('');
      }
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

  const addConversationMessage = (type: ConversationMessageType, content: string, data?: any, isQueued?: boolean) => {
    const message: ConversationMessage = {
      id: `msg-${Date.now()}-${Math.random()}`,
      type,
      content,
      data,
      timestamp: new Date(),
      isQueued: isQueued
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
  // Note: This is wrapped with sequence check in processConversationQuery
  const handleSupervisorStream = (event: SupervisorStreamEvent, querySequence?: number) => {
    // Check if this event belongs to the current query (sequence check)
    if (querySequence !== undefined && querySequence !== querySequenceRef.current) {
      console.log('[SUPERVISOR_STREAM_HANDLER] Ignoring stale event from query', querySequence, '- current is', querySequenceRef.current);
      return;
    }

    console.log('[SUPERVISOR_STREAM_HANDLER] Handling supervisor stream event:', event.event_type, 'sequence:', querySequence);

    if (event.event_type === 'supervisor_message_start') {
      // Track message ID for reference, but don't create streaming message
      // Content will be rendered from final_response event
      const messageId = `msg-${Date.now()}-${Math.random()}`;
      streamingMessageIdRef.current = messageId;
      accumulatedStreamTextRef.current = '';

      console.log('[SUPERVISOR_STREAM_HANDLER] Message start tracked:', messageId);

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
      
      // Update accumulated text in ref (used for final message fallback, not for thinking display)
      accumulatedStreamTextRef.current += delta;

      console.log('[SUPERVISOR_STREAM_HANDLER] Delta received:', {
        delta: delta.substring(0, 50),
        totalLength: accumulatedStreamTextRef.current.length,
        messageId: currentMessageId
      });

      // Note: Don't display supervisor_text_delta in ThinkingIndicator - it contains JSON response
      // Human-readable thinking comes from agent_thinking events instead
    } else if (event.event_type === 'supervisor_message_stop') {
      // Message stream stopped - content will come from final_response event
      console.log('[SUPERVISOR_STREAM_HANDLER] Message stop received');
    } else if (event.event_type === 'supervisor_message') {
      // Complete message received - use the clean text from this event
      const messageEvent = event as SupervisorMessageEvent;
      const contentItem = messageEvent.data.content[0];

      // Handle toolUse messages - add to thinking indicator and update pipeline steps
      if (contentItem?.toolUse) {
        const toolName = contentItem.toolUse.name;
        const toolId = contentItem.toolUse.toolUseId;

        // Track that this tool was called (used to determine if final_response should be ignored)
        calledToolsRef.current.add(toolName);

        // Map tool names to friendly display names
        const toolDisplayNames: Record<string, string> = {
          'metadata_agent_tool': 'Analyzing metadata and schema...',
          'query_exec_agent_tool': 'Generating and executing SQL query...',
          'visualization_agent_tool': 'Creating visualization and insights...',
        };

        // Map tool names to pipeline stages
        const toolToStage: Record<string, string> = {
          'metadata_agent_tool': 'metadata',
          'query_exec_agent_tool': 'sql',
          'visualization_agent_tool': 'results',
        };

        const displayMessage = toolDisplayNames[toolName] || `Running ${toolName}...`;
        const stageId = toolToStage[toolName];

        console.log('[SUPERVISOR_STREAM_HANDLER] Tool called:', toolName, 'stage:', stageId);

        // Clear thinking text when moving to a new tool - thinking has been shown, now tool is executing
        setCurrentThinking("");

        // Check if this is a viz-only request (viz agent called without query_exec)
        // If so, immediately mark metadata/sql/execution as skipped
        const isVizOnlyRequest = toolName === 'visualization_agent_tool' &&
                                  !calledToolsRef.current.has('query_exec_agent_tool');

        // Update pipeline steps to show this stage as running
        // Also mark skipped stages immediately for viz-only requests
        if (stageId) {
          setSteps(prevSteps => prevSteps.map(step => {
            // Mark current stage as running
            if (step.id === stageId) {
              return { ...step, status: 'running' as const };
            }
            // For viz-only requests, immediately mark metadata/sql/execution as skipped
            if (isVizOnlyRequest && (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution')) {
              return { ...step, status: 'skipped' as const };
            }
            return step;
          }));

          if (isVizOnlyRequest) {
            console.log('[SUPERVISOR_STREAM_HANDLER] Viz-only request - marked metadata/sql/execution as skipped immediately');
          }
        }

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

      // Handle toolResult messages - parse and render tool output progressively
      if (contentItem?.toolResult) {
        const toolResult = contentItem.toolResult;
        const toolId = toolResult.toolUseId;
        const status = toolResult.status;

        console.log('[SUPERVISOR_STREAM_HANDLER] Tool result received:', toolId, status);

        // Update session logs (existing functionality)
        setSessionLogs(prevLogs => {
          const logEntry = prevLogs.find(log => log.id === `tool_${toolId}`);
          if (logEntry) {
            let stageId: string | null = null;
            if (logEntry.message.includes('metadata')) stageId = 'metadata';
            else if (logEntry.message.includes('SQL') || logEntry.message.includes('query')) stageId = 'sql';
            else if (logEntry.message.includes('visualization')) stageId = 'results';

            if (stageId) {
              setSteps(prevSteps => prevSteps.map(step =>
                step.id === stageId ? { ...step, status: 'completed' as const } : step
              ));
            }
          }

          return prevLogs.map(log =>
            log.id === `tool_${toolId}`
              ? { ...log, status: 'completed' as const, duration: (new Date().getTime() - log.timestamp.getTime()) / 1000 }
              : log
          );
        });

        // NEW: Parse and render tool results progressively
        if (status === 'success') {
          try {
            const resultContent = toolResult.content;
            if (resultContent && Array.isArray(resultContent) && resultContent[0]?.text) {
              const resultText = resultContent[0].text;
              const toolOutput = JSON.parse(resultText);
              const agentName = toolOutput._agent_metrics?.agent_name;

              // Track that this tool was called (for final_response skip logic)
              // This handles cases where toolUse event wasn't received but toolResult was
              if (agentName) {
                const agentToToolMap: Record<string, string> = {
                  'queryexec': 'query_exec_agent_tool',
                  'viz': 'visualization_agent_tool',
                  'metadata': 'metadata_agent_tool',
                };
                const toolName = agentToToolMap[agentName];
                if (toolName) {
                  calledToolsRef.current.add(toolName);
                  console.log('[PROGRESSIVE_RENDER] Tracked tool from toolResult:', toolName);
                }
              }

              console.log('[PROGRESSIVE_RENDER] Tool completed:', agentName, {
                hasQuery: !!toolOutput.query,
                hasData: !!toolOutput.data,
                hasVisualization: !!toolOutput.visualization
              });

              // Render based on agent type
              if (agentName === 'queryexec') {
                // FAQ/Saved path: query/data already added via pipeline_progress - skip duplicate, but mark so final_response skips too
                if (conversationProgressiveRef.current.queryAdded && conversationProgressiveRef.current.dataAdded) {
                  renderedToolsRef.current.add('queryexec');
                  setSteps(prevSteps => prevSteps.map(step =>
                    step.id === 'sql' || step.id === 'execution'
                      ? { ...step, status: 'completed' as const }
                      : step
                  ));
                } else if (!renderedToolsRef.current.has('queryexec')) {
                  renderedToolsRef.current.add('queryexec');

                  console.log('[PROGRESSIVE_RENDER] Rendering query immediately');
                  addConversationMessage('assistant-query', 'Query', { sql: toolOutput.query || '' });

                  const dataArray = Array.isArray(toolOutput.data) ? toolOutput.data : [];
                  console.log('[PROGRESSIVE_RENDER] Rendering data table immediately:', dataArray.length, 'rows');
                  addConversationMessage('assistant-data', 'Data', {
                    tableData: dataArray,
                    convertedData: dataArray,
                    kpis: []  // KPIs will be updated when viz tool completes
                  });

                  setSteps(prevSteps => prevSteps.map(step =>
                    step.id === 'sql' || step.id === 'execution'
                      ? { ...step, status: 'completed' as const }
                      : step
                  ));
                }
              }

              if (agentName === 'viz' && !renderedToolsRef.current.has('viz')) {
                // Mark as rendered
                renderedToolsRef.current.add('viz');

                const viz = toolOutput.visualization || {};

                // Update existing data message with KPIs if available
                if (viz.kpis && viz.kpis.length > 0) {
                  console.log('[PROGRESSIVE_RENDER] Updating data message with KPIs');
                  // Update the last data message to include KPIs
                  setConversation(prev => {
                    const lastDataMsgIndex = [...prev].reverse().findIndex(m => m.type === 'assistant-data');
                    if (lastDataMsgIndex !== -1) {
                      const actualIndex = prev.length - 1 - lastDataMsgIndex;
                      const updatedMessages = [...prev];
                      updatedMessages[actualIndex] = {
                        ...updatedMessages[actualIndex],
                        data: {
                          ...updatedMessages[actualIndex].data,
                          kpis: viz.kpis
                        }
                      };
                      return updatedMessages;
                    }
                    return prev;
                  });
                }

                // Always render visualization chart (show "No data available" if empty)
                console.log('[PROGRESSIVE_RENDER] Rendering visualization immediately');
                if (viz.chart || viz.visualization) {
                  const transformed = transformVisualization(viz);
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
                } else {
                  // No chart data - render empty visualization
                  addConversationMessage('assistant-visualization', 'Visualization', {
                    description: '',
                    type: '',
                    chartData: [],
                    config: {},
                    dataKeys: []
                  });
                }

                // Always render insights (show "No data available" if empty)
                const insights = viz.insights || {};
                console.log('[PROGRESSIVE_RENDER] Rendering insights immediately');
                addConversationMessage('assistant-insights', 'Insights', {
                  key_findings: insights.key_findings || [],
                  strategic_analysis: insights.strategic_analysis || [],
                  recommendations: insights.recommendations || []
                });

                // Update pipeline progress - mark results as completed
                // Also check if this is a viz-only request (no queryexec) and mark skipped stages
                const isVizOnlyRequest = !calledToolsRef.current.has('query_exec_agent_tool');

                setSteps(prevSteps => prevSteps.map(step => {
                  if (step.id === 'results') {
                    return { ...step, status: 'completed' as const };
                  }
                  // For viz-only requests, mark metadata/sql/execution as skipped immediately
                  if (isVizOnlyRequest && (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution')) {
                    return { ...step, status: 'skipped' as const };
                  }
                  return step;
                }));

                if (isVizOnlyRequest) {
                  console.log('[PROGRESSIVE_RENDER] Viz-only request detected - marked metadata/sql/execution as skipped');
                }

                // Scenario 1: Progressive rendering worked - wait for UI to render before releasing lock
                // Set pending lock release with current query sequence
                console.log('[PROGRESSIVE_RENDER] All cards queued - waiting for UI render before releasing lock, sequence:', querySequence);
                setPendingLockRelease(querySequence || querySequenceRef.current);
              }

              // Metadata agent - just log, nothing to render
              if (agentName === 'metadata') {
                renderedToolsRef.current.add('metadata');
                console.log('[PROGRESSIVE_RENDER] Metadata completed (nothing to render)');
              }
            }
          } catch (parseError) {
            console.error('[PROGRESSIVE_RENDER] Failed to parse tool result:', parseError);
          }
        }

        return;
      }

      // Text content in supervisor_message is intermediate thinking text (Step 1, Step 2, etc.)
      // This is now handled by the ThinkingIndicator and final content comes from final_response
      // So we just log it and skip rendering
      if (contentItem?.text) {
        console.log('[SUPERVISOR_STREAM_HANDLER] Skipping supervisor_message text (handled by final_response):', contentItem.text.substring(0, 100));
      }
    } else if (event.event_type === 'final_response') {
      // Process final_response to render query, data, visualization, insights
      const finalEvent = event as FinalResponseStreamEvent;
      const responseData = finalEvent.data;

      // Helper to check if a value indicates "not called", "not required", or empty
      const isNotCalledOrEmpty = (value: any): boolean => {
        if (value === 'not_called' || value === 'not_required' || value === null || value === undefined) return true;
        if (Array.isArray(value) && value.length === 0) return true;
        if (typeof value === 'object' && Object.keys(value).length === 0) return true;
        return false;
      };

      console.log('[SUPERVISOR_STREAM_HANDLER] Processing final_response event:', {
        hasQuery: !!responseData.query && responseData.query !== 'not_called',
        hasData: !!responseData.data && !isNotCalledOrEmpty(responseData.data),
        hasVisualization: !!responseData.visualization && !isNotCalledOrEmpty(responseData.visualization),
        hasInsights: !!responseData.insights && !isNotCalledOrEmpty(responseData.insights),
        hasMessage: !!responseData.message,
        toolsCalled: Array.from(calledToolsRef.current)
      });

      // If any tools were called, skip final_response - data was rendered from toolResult
      // Only use final_response for pure conversational responses (no tools called, e.g., "hi", "what was my last question")
      if (calledToolsRef.current.size > 0) {
        console.log('[FINAL_RESPONSE] Tools were called - skipping final_response (data rendered from toolResult):', Array.from(calledToolsRef.current));

        // For viz-only requests (viz called but NOT queryexec), mark skipped stages
        const vizCalled = calledToolsRef.current.has('visualization_agent_tool');
        const queryExecCalled = calledToolsRef.current.has('query_exec_agent_tool');

        // IMPORTANT: If insights weren't already rendered (viz tool not called), add insights from final_response
        // This ensures Export/Share buttons appear for all tool-based responses
        if (!renderedToolsRef.current.has('viz')) {
          console.log('[FINAL_RESPONSE] Adding insights for non-viz tool response');
          // Extract insights from final_response if available
          const rawInsights = responseData.insights;
          const insightsData = (typeof rawInsights === 'object' && !Array.isArray(rawInsights))
            ? rawInsights as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] }
            : {} as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] };

          addConversationMessage('assistant-insights', 'Insights', {
            key_findings: insightsData.key_findings || [],
            strategic_analysis: insightsData.strategic_analysis || [],
            recommendations: insightsData.recommendations || []
          });
        }

        if (vizCalled && !queryExecCalled) {
          // Viz-only request: mark metadata, sql, execution as skipped
          console.log('[FINAL_RESPONSE] Viz-only request - marking metadata/sql/execution as skipped');
          setSteps(prevSteps => prevSteps.map(step => {
            if (step.id === 'metadata' || step.id === 'sql' || step.id === 'execution') {
              return { ...step, status: 'skipped' as const };
            }
            // Ensure router, guardrails, supervisor, results are completed
            if (step.id === 'router' || step.id === 'guardrails' || step.id === 'supervisor' || step.id === 'results') {
              return { ...step, status: 'completed' as const };
            }
            return step;
          }));
        } else {
          // For other tool requests (query_exec, metadata, etc.), just mark Results as completed
          console.log('[FINAL_RESPONSE] Tool request completed - marking results as completed');
          setSteps(prevSteps => prevSteps.map(step =>
            step.id === 'results' ? { ...step, status: 'completed' as const } : step
          ));
        }

        // Reset refs for next query
        calledToolsRef.current.clear();
        seenPipelineStagesRef.current.clear();
        renderedToolsRef.current.clear();
        conversationProgressiveRef.current = { queryAdded: false, dataAdded: false };
        return;
      }

      // Check if this is a conversational response (all pipeline fields are "not_called" or empty)
      const isConversationalResponse =
        isNotCalledOrEmpty(responseData.query) &&
        isNotCalledOrEmpty(responseData.data) &&
        isNotCalledOrEmpty(responseData.visualization) &&
        isNotCalledOrEmpty(responseData.insights);

      if (isConversationalResponse) {
        // Build message from explicit message field OR from non-standard fields OR from accumulated stream text
        // Filter out 'not_required' as it indicates no message needed
        let messageText = (responseData.message && responseData.message !== 'not_required')
          ? responseData.message
          : '';

        // If no explicit message, build from other fields in the response
        if (!messageText) {
          const standardFields = ['type', 'query', 'data', 'visualization', 'insights', 'message', 'data_total_rows', 'data_truncated', 'agent_metrics'];
          const extraFields = Object.keys(responseData).filter(k => !standardFields.includes(k));

          if (extraFields.length > 0) {
            const messageParts: string[] = [];
            for (const key of extraFields) {
              const value = (responseData as any)[key];
              const formattedKey = key.replace(/_/g, ' ').replace(/\b\w/g, (c: string) => c.toUpperCase());

              if (Array.isArray(value)) {
                const items = value.map((item: any) => {
                  if (typeof item === 'object' && item !== null) {
                    return '  - ' + Object.entries(item).map(([k, v]) => `${k}: ${v}`).join(', ');
                  }
                  return `  - ${item}`;
                }).join('\n');
                messageParts.push(`**${formattedKey}:**\n${items}`);
              } else if (typeof value === 'string' && value.trim()) {
                messageParts.push(`**${formattedKey}:** ${value}`);
              }
            }
            messageText = messageParts.join('\n\n');
          }
        }

        // If still no message, use the accumulated stream text (the actual response from supervisor)
        if (!messageText && accumulatedStreamTextRef.current.trim()) {
          messageText = accumulatedStreamTextRef.current.trim();
          console.log('[SUPERVISOR_STREAM_HANDLER] Using accumulated stream text for conversational message:', messageText.substring(0, 100));
        }

        if (messageText) {
          const newMessageId = `msg-${Date.now()}-${Math.random()}`;
          const newMessage: ConversationMessage = {
            id: newMessageId,
            type: 'assistant-streaming',
            content: messageText,
            timestamp: new Date(),
            isStreaming: false
          };
          setConversation(prev => [...prev, newMessage]);
        } else {
          console.warn('[SUPERVISOR_STREAM_HANDLER] Conversational response with no message content');
        }
      } else {
        // Structured response with query/data/visualization/insights
        // Only render components that weren't already rendered progressively
        // Always show all 4 cards (with "No data available" if empty)

        // Add SQL query message (only if not already rendered via tool_result or pipeline_progress FAQ/Saved)
        if (!renderedToolsRef.current.has('queryexec') && !conversationProgressiveRef.current.queryAdded) {
          console.log('[FINAL_RESPONSE] Rendering query (not rendered progressively)');
          const queryValue = (responseData.query && responseData.query !== 'not_called') ? responseData.query : '';
          addConversationMessage('assistant-query', 'Query', { sql: queryValue });
        } else {
          console.log('[FINAL_RESPONSE] Skipping query - already rendered progressively');
        }

        // Add data message (only if not already rendered via tool_result or pipeline_progress FAQ/Saved)
        if (!renderedToolsRef.current.has('queryexec') && !conversationProgressiveRef.current.dataAdded) {
          console.log('[FINAL_RESPONSE] Rendering data (not rendered progressively)');
          const dataArray = (responseData.data && responseData.data !== 'not_called' && Array.isArray(responseData.data))
            ? responseData.data
            : [];
          addConversationMessage('assistant-data', 'Data', {
            tableData: dataArray,
            convertedData: dataArray,
            kpis: responseData.visualization?.kpis || []
          });
        } else {
          console.log('[FINAL_RESPONSE] Skipping data - already rendered progressively');
        }

        // Add visualization message (only if not already rendered)
        if (!renderedToolsRef.current.has('viz')) {
          console.log('[FINAL_RESPONSE] Rendering visualization (not rendered progressively)');
          if (responseData.visualization && responseData.visualization !== 'not_called' && typeof responseData.visualization === 'object') {
            const viz = responseData.visualization;
            const transformed = transformVisualization(viz);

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
          } else {
            // No visualization data - render empty
            addConversationMessage('assistant-visualization', 'Visualization', {
              description: '',
              type: '',
              chartData: [],
              config: {},
              dataKeys: []
            });
          }
        } else {
          console.log('[FINAL_RESPONSE] Skipping visualization - already rendered progressively');
        }

        // Add insights message (only if not already rendered)
        if (!renderedToolsRef.current.has('viz')) {
          console.log('[FINAL_RESPONSE] Rendering insights (not rendered progressively)');
          const insights = (responseData.insights && responseData.insights !== 'not_called' && typeof responseData.insights === 'object')
            ? responseData.insights
            : {};
          addConversationMessage('assistant-insights', 'Insights', {
            key_findings: insights.key_findings || [],
            strategic_analysis: insights.strategic_analysis || [],
            recommendations: insights.recommendations || []
          });
        } else {
          console.log('[FINAL_RESPONSE] Skipping insights - already rendered progressively');
        }
      }

      // Mark 'results' step as completed now that final_response has arrived
      setSteps(prevSteps => prevSteps.map(step =>
        step.id === 'results' ? { ...step, status: 'completed' as const } : step
      ));

      // Clear thinking text and accumulated text
      setCurrentThinking("");
      accumulatedStreamTextRef.current = '';

      // Scenario 2: Only release lock if progressive rendering didn't work
      if (!renderedToolsRef.current.has('viz')) {
        console.log('[FINAL_RESPONSE] Progressive rendering did not complete - releasing lock');
        setIsProcessingConversation(false);
      } else {
        console.log('[FINAL_RESPONSE] Lock already released via progressive rendering');
      }
      return;
    } else if (event.event_type === 'tool_execution_result') {
      // Handle tool execution results - add query, data, visualization to conversation
      const toolEvent = event as ToolExecutionResultEvent;
      
      console.log('Tool execution result in conversation:', toolEvent.tool_name);
      
      // Add SQL query message (unless already added via pipeline_progress for FAQ/Saved - avoids duplicates)
      if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.query && !conversationProgressiveRef.current.queryAdded) {
        addConversationMessage('assistant-query', 'Query', { sql: toolEvent.data.result.query });
      }
      
      // Add data message (unless already added progressively for FAQ/Saved)
      if (toolEvent.tool_name === 'query_exec_agent_tool' && toolEvent.data?.result?.data && !conversationProgressiveRef.current.dataAdded) {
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

  const processConversationQuery = async (queryText: string, skipSaveToRecent = false) => {
    try {
      setIsProcessingConversation(true);
      setCurrentQuery(queryText);
      setApiError(null);
      setSessionLogs([]); // Clear previous session logs for new query
    setCurrentThinking(""); // Clear current thinking message
      resetSteps(); // Reset pipeline steps for new query
      setIsQueryFlow(false); // Will be set to true when router confirms query flow
      setShowPipelineProgress(false); // Hidden by default - will be shown when router confirms query flow

      // Clear any existing timers
      clearConversationTimers();
      
      // Reset streaming refs for new query
      streamingMessageIdRef.current = null;
      accumulatedStreamTextRef.current = '';
      previousMessageIdsRef.current = [];
      finalMessageProcessedRef.current.clear();

      // Reset rendered tools tracking for new query
      renderedToolsRef.current.clear();
      // Reset called tools tracking for new query (determines if final_response should be ignored)
      calledToolsRef.current.clear();
      // Reset seen pipeline stages for new query (used to detect viz-only requests)
      seenPipelineStagesRef.current.clear();
      // Reset progressive FAQ/Saved Query message tracking for new query
      conversationProgressiveRef.current = { queryAdded: false, dataAdded: false };

      // Reset pending lock release from previous query
      setPendingLockRelease(null);

      // Increment query sequence to ignore stale events from previous queries
      querySequenceRef.current += 1;
      const thisQuerySequence = querySequenceRef.current;
      console.log('[QUERY_START] New query sequence:', thisQuerySequence);

      // Clear thinking messages for new query
      setThinkingMessages([]);

      // Note: User message and input clearing are now handled by handleQuerySubmit
      // before this function is called (via the queue system)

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
      
      // Create wrapped handler that captures this query's sequence via closure
      const wrappedSupervisorStreamHandler = (event: SupervisorStreamEvent) => {
        handleSupervisorStream(event, thisQuerySequence);
      };

      // Call API with supervisor stream handler, progress callback, and thinking callback
      await apiExecuteQuery({
        query: queryText,
        sessionId: currentSessionId,
        onProgress: handlePipelineProgress,  // Track pipeline stages in conversation mode
        onSupervisorStream: wrappedSupervisorStreamHandler,
        onAgentThinking: handleAgentThinking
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
      
      // Save to recent queries (skip if this is a re-execution from recent/saved/FAQ query click)
      if (!skipSaveToRecent) {
        try {
          await saveRecentQueryToBackend(queryText);
          const updatedRecent = await getRecentQueries();
          setRecentQueries(updatedRecent);
        } catch (error) {
          console.error('Failed to save recent query:', error);
        }
      } else {
        console.log('[QUEUE] Skipping save to recent queries (re-execution from sidebar click)');
      }

    } catch (error) {
      console.error('Error processing conversation query:', error);
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsProcessingConversation(false);

      // Clear rendered tools tracking on error
      renderedToolsRef.current.clear();
      // Clear called tools tracking on error
      calledToolsRef.current.clear();
      // Clear seen pipeline stages on error
      seenPipelineStagesRef.current.clear();
      // Reset progressive FAQ/Saved Query message tracking on error
      conversationProgressiveRef.current = { queryAdded: false, dataAdded: false };

      // Add error message to conversation
      addConversationMessage('assistant-streaming', errorMessage);
    }
  };

  // Process FAQ query in conversation mode (called from queue)
  const processFaqConversationQuery = async (faqId: string, queryText: string) => {
    try {
      setIsProcessingConversation(true);
      setCurrentQuery(queryText);
      setApiError(null);
      setSessionLogs([]);
      setCurrentThinking("");
      resetSteps();
      setIsQueryFlow(true);
      setShowPipelineProgress(true);

      clearConversationTimers();

      streamingMessageIdRef.current = null;
      accumulatedStreamTextRef.current = '';
      renderedToolsRef.current.clear();
      calledToolsRef.current.clear();
      seenPipelineStagesRef.current.clear();
      conversationProgressiveRef.current = { queryAdded: false, dataAdded: false };
      setPendingLockRelease(null);

      querySequenceRef.current += 1;
      const thisQuerySequence = querySequenceRef.current;
      console.log('[FAQ_QUEUE] Processing FAQ, sequence:', thisQuerySequence);

      // Create or get session ID
      let currentSessionId = sessionStorage.getItem('quinsight-session-id') || sessionId;
      if (!currentSessionId) {
        try {
          const sessionResponse = await createSession();
          currentSessionId = sessionResponse.sessionId;
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        } catch (error) {
          console.error('Failed to create session:', error);
          currentSessionId = generateSessionId();
          setSessionId(currentSessionId);
          sessionStorage.setItem('quinsight-session-id', currentSessionId);
        }
      } else if (currentSessionId !== sessionId) {
        setSessionId(currentSessionId);
      }

      const wrappedSupervisorStreamHandler = (event: SupervisorStreamEvent) => {
        handleSupervisorStream(event, thisQuerySequence);
      };

      await executeFaqById(
        faqId,
        currentSessionId,
        0,
        handlePipelineProgress,
        wrappedSupervisorStreamHandler,
        handleAgentThinking
      );

      setIsProcessingConversation(false);
    } catch (error) {
      console.error('Error processing FAQ in queue:', error);
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsProcessingConversation(false);

      renderedToolsRef.current.clear();
      calledToolsRef.current.clear();
      seenPipelineStagesRef.current.clear();
      conversationProgressiveRef.current = { queryAdded: false, dataAdded: false };

      addConversationMessage('assistant-streaming', errorMessage);
      throw error; // Re-throw to be caught by queue processor
    }
  };

  // Process the conversation queue - ensures questions are handled one at a time
  const processConversationQueue = async () => {
    // If already processing or queue is empty, do nothing
    if (isProcessingQueueRef.current || conversationQueueRef.current.length === 0) {
      return;
    }

    isProcessingQueueRef.current = true;
    const queueItem = conversationQueueRef.current.shift()!;
    const { query: queryText, messageShown, skipSaveToRecent = false, isFaq = false, faqId } = queueItem;

    // Update queue state for UI
    setQueuedQuestions(conversationQueueRef.current.map(q => q.query));

    // Track current processing query - message will be shown on first pipeline_progress (if not already shown)
    currentProcessingQueryRef.current = queryText;
    currentQueryMessageShownRef.current = messageShown;

    console.log(`[QUEUE] Processing: "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}" (isFaq: ${isFaq}, messageShown: ${messageShown}, skipSaveToRecent: ${skipSaveToRecent})`);

    try {
      if (isFaq && faqId) {
        // Process as FAQ request
        await processFaqConversationQuery(faqId, queryText);
      } else {
        // Process as regular query
        await processConversationQuery(queryText, skipSaveToRecent);
      }
      console.log(`[QUEUE] Completed: "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}"`);
    } catch (error) {
      console.error(`[QUEUE] Error processing: "${queryText.substring(0, 50)}..."`, error);
      // On error, show the message if it wasn't shown yet
      if (!currentQueryMessageShownRef.current && currentProcessingQueryRef.current) {
        addConversationMessage('user', currentProcessingQueryRef.current);
      }
    } finally {
      isProcessingQueueRef.current = false;
      currentProcessingQueryRef.current = null;
      currentQueryMessageShownRef.current = false;

      if (conversationQueueRef.current.length === 0) {
        console.log('[QUEUE] Queue empty');
        setQueuedQuestions([]);
      } else {
        console.log(`[QUEUE] ${conversationQueueRef.current.length} question(s) remaining in queue`);
      }

      // Process next question in queue
      processConversationQueue();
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

  // Cancel a queued question by index - works for both conversation and dashboard modes
  const handleCancelQueuedQuestion = (index: number) => {
    if (viewMode === 'conversation') {
      if (index < 0 || index >= conversationQueueRef.current.length) {
        console.log(`[QUEUE] Invalid index to cancel: ${index}`);
        return;
      }
      const cancelledQuestion = conversationQueueRef.current[index].query;
      conversationQueueRef.current.splice(index, 1);
      setQueuedQuestions(conversationQueueRef.current.map(q => q.query));
      console.log(`[QUEUE] Cancelled conversation question #${index + 1}: "${cancelledQuestion.substring(0, 50)}..." (${conversationQueueRef.current.length} remaining)`);
    } else {
      // Dashboard mode
      if (index < 0 || index >= dashboardQueueRef.current.length) {
        console.log(`[DASHBOARD_QUEUE] Invalid index to cancel: ${index}`);
        return;
      }
      const cancelledQuestion = dashboardQueueRef.current[index].query;
      dashboardQueueRef.current.splice(index, 1);
      setQueuedQuestions(dashboardQueueRef.current.map(q => q.query));
      console.log(`[DASHBOARD_QUEUE] Cancelled question #${index + 1}: "${cancelledQuestion.substring(0, 50)}..." (${dashboardQueueRef.current.length} remaining)`);
    }
  };

  // Mark a conversation message as displayed (typewriter animation completed)
  // This prevents re-animation when switching between modes
  const handleMessageDisplayed = (messageId: string) => {
    setConversation(prev => prev.map(msg =>
      msg.id === messageId ? { ...msg, hasBeenDisplayed: true } : msg
    ));
  };

  // @ts-ignore - Unused function, kept for potential future use
  const _handleLogsComplete = () => {
    // Session tracing logs completed - pipeline updates now come from backend events via handlePipelineProgress
    // No longer need to manually animate steps here
  };

  const executeQuery = async (queryText: string, _isRetry = false, skipSaveToRecent = false) => {
    if (viewMode === 'conversation') {
      // Use queue for conversation mode to ensure sequential processing
      // Check if this message should be queued (not shown yet) or shown immediately
      const shouldQueue = conversationQueueRef.current.length > 0 || isProcessingQueueRef.current;

      // Clear input field immediately
      setQuery("");

      if (shouldQueue) {
        // Queue is not empty or we're processing - DON'T show message yet
        // It will be shown when first pipeline_progress arrives
        conversationQueueRef.current.push({ query: queryText, messageShown: false, skipSaveToRecent });
        // Update state to show queue indicator in UI
        setQueuedQuestions(conversationQueueRef.current.map(q => q.query));
        console.log(`[QUEUE] Queued (hidden): "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}" (queue length: ${conversationQueueRef.current.length})`);
      } else {
        // Queue is empty and not processing - show message immediately and process
        addConversationMessage('user', queryText);
        conversationQueueRef.current.push({ query: queryText, messageShown: true, skipSaveToRecent });
        console.log(`[QUEUE] Added to queue: "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}" (queue length: ${conversationQueueRef.current.length})`);
      }

      // Try to process the queue
      processConversationQueue();
      return;
    }

    // Dashboard mode - use queue for sequential processing
    const shouldQueueDashboard = dashboardQueueRef.current.length > 0 || isDashboardProcessingQueueRef.current;

    // Clear input field immediately
    setQuery('');

    if (shouldQueueDashboard) {
      // Add to dashboard queue
      dashboardQueueRef.current.push({ query: queryText });
      setQueuedQuestions(dashboardQueueRef.current.map(q => q.query));
      console.log(`[DASHBOARD_QUEUE] Queued: "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}" (queue length: ${dashboardQueueRef.current.length})`);
      return;
    }

    // Not queued - add to queue and process
    dashboardQueueRef.current.push({ query: queryText });
    processDashboardQueue();
  };

  // Process dashboard queue - one query at a time
  const processDashboardQueue = async () => {
    if (isDashboardProcessingQueueRef.current || dashboardQueueRef.current.length === 0) {
      return;
    }

    isDashboardProcessingQueueRef.current = true;
    const queueItem = dashboardQueueRef.current.shift()!;
    const { query: queryText, isFaq = false, faqId } = queueItem;

    // Update queue state for UI
    setQueuedQuestions(dashboardQueueRef.current.map(q => q.query));
    console.log(`[DASHBOARD_QUEUE] Processing: "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}" (isFaq: ${isFaq})`);

    try {
      if (isFaq && faqId) {
        // Process as FAQ request
        await executeDashboardFaqInternal(faqId, queryText);
      } else {
        // Process as regular query
        await executeDashboardQueryInternal(queryText);
      }
      console.log(`[DASHBOARD_QUEUE] Completed: "${queryText.substring(0, 50)}${queryText.length > 50 ? '...' : ''}"`);
    } catch (error) {
      console.error(`[DASHBOARD_QUEUE] Error: "${queryText.substring(0, 50)}..."`, error);
    } finally {
      isDashboardProcessingQueueRef.current = false;

      if (dashboardQueueRef.current.length === 0) {
        console.log('[DASHBOARD_QUEUE] Queue empty');
        setQueuedQuestions([]);
      } else {
        console.log(`[DASHBOARD_QUEUE] ${dashboardQueueRef.current.length} question(s) remaining`);
        // Process next question
        processDashboardQueue();
      }
    }
  };

  // Internal dashboard query execution
  const executeDashboardQueryInternal = async (queryText: string) => {
    // Dashboard execution logic
    setIsViewingRecentQuery(false);
    setQueryResult(null);
    setDashboardSessionLogs([]);
    clearAllTimers();
    setDashboardCurrentQuery(queryText);
    setDashboardAppState('running');
    setIsAnimating(true);
    setIsLoading(true);
    setApiError(null);
    resetDashboardSteps();
    setSessionKey(prev => prev + 1);

    // Increment dashboard query sequence to ignore stale events from previous queries
    dashboardQuerySequenceRef.current += 1;
    const thisDashboardQuerySequence = dashboardQuerySequenceRef.current;

    // Reset tab states for progressive rendering and show output card immediately
    // All tabs start as 'processing' (cyan blinking) and turn 'complete' (green) when data arrives
    setDashboardTabStates({
      query: { status: 'processing', data: null },
      data: { status: 'processing', data: null },
      visualization: { status: 'processing', data: null },
      insights: { status: 'processing', data: null }
    });
    setShowDashboardOutputCard(true);
    dashboardRenderedToolsRef.current.clear();
    dashboardCalledToolsRef.current.clear();
    seenDashboardPipelineStagesRef.current.clear();

    // Note: questionsAsked is now tracked in accumulatedSessionMetrics when metrics are extracted from response

    // Create or get session ID - ensure we have one before making query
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

    // Call API with dashboard-specific callbacks including supervisor stream for progressive rendering
    try {
      const response = await apiExecuteQuery({
        query: queryText,
        sessionId: currentSessionId,
        onProgress: handleDashboardPipelineProgress,
        onAgentThinking: handleDashboardAgentThinking,
        // Wrap handler to pass query sequence - prevents stale Q1 results appearing in Q2
        onSupervisorStream: (event) => handleDashboardSupervisorStream(event, thisDashboardQuerySequence)
      });

      // Note: Progressive rendering via handleDashboardSupervisorStream updates UI as toolResults arrive
      // The response here is the final complete response

      // Check if this response is still for the current query (not stale from Q1 when Q2 is active)
      if (thisDashboardQuerySequence !== dashboardQuerySequenceRef.current) {
        console.log('[DASHBOARD_EXECUTE_QUERY] Ignoring stale response from query', thisDashboardQuerySequence, '- current is', dashboardQuerySequenceRef.current);
        return;
      }

      if (response.success && response.data) {
        // Only update queryResult if progressive rendering didn't already do it
        // This ensures we have complete data even if progressive rendering missed something
        setQueryResult(prev => {
          if (!prev || !prev.data) {
            return response;
          }
          // Merge any missing data from final response
          return {
            ...response,
            data: {
              ...response.data,
              sqlQuery: prev.data.sqlQuery || response.data.sqlQuery,
              tableData: prev.data.tableData || response.data.tableData,
              summary: {
                ...response.data.summary,
                ...prev.data.summary
              }
            }
          };
        });
        setApiError(null);
        setIsAnimating(false);
        setDashboardAppState('results');
        setDashboardCurrentThinking(''); // Clear thinking text when query completes

        // Mark all tabs as complete (in case progressive rendering missed any)
        setDashboardTabStates(prev => ({
          query: { ...prev.query, status: 'complete' },
          data: { ...prev.data, status: 'complete' },
          visualization: { ...prev.visualization, status: 'complete' },
          insights: { ...prev.insights, status: 'complete' }
        }));

        // Mark pending/running pipeline steps as completed
        setDashboardSteps(prevSteps => prevSteps.map(step =>
          (step.status === 'pending' || step.status === 'running')
            ? { ...step, status: 'completed' as const }
            : step
        ));

        // Extract metrics
        if (response.agent_metrics_combined) {
          const metrics = extractMetricsFromAgentMetrics(response.agent_metrics_combined);
          setAccumulatedSessionMetrics(prev => ({
            ...metrics,
            questionsAsked: prev.questionsAsked + 1,
          }));
        } else {
          setAccumulatedSessionMetrics(prev => ({
            ...prev,
            questionsAsked: prev.questionsAsked + 1,
          }));
        }

        // Save to recent queries
        try {
          await saveRecentQueryToBackend(queryText);
          const updatedRecentQueries = await getRecentQueries();
          setRecentQueries(updatedRecentQueries);
        } catch (error) {
          console.error('Error in recent queries save/refresh flow:', error);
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
      setDashboardAppState('empty');
      setShowDashboardOutputCard(false);
    }
  };

  // Internal dashboard FAQ execution (called by queue processor)
  const executeDashboardFaqInternal = async (faqId: string, queryText: string) => {
    // Dashboard FAQ execution logic
    setIsViewingRecentQuery(false);
    setQueryResult(null);
    setDashboardSessionLogs([]);
    clearAllTimers();
    setDashboardCurrentQuery(queryText);
    setDashboardAppState('running');
    setIsAnimating(true);
    setIsLoading(true);
    setApiError(null);
    resetDashboardSteps();
    setSessionKey(prev => prev + 1);

    // Increment dashboard query sequence to ignore stale events from previous queries
    dashboardQuerySequenceRef.current += 1;
    const thisDashboardQuerySequence = dashboardQuerySequenceRef.current;

    // Reset tab states for progressive rendering and show output card immediately
    setDashboardTabStates({
      query: { status: 'processing', data: null },
      data: { status: 'processing', data: null },
      visualization: { status: 'processing', data: null },
      insights: { status: 'processing', data: null }
    });
    setShowDashboardOutputCard(true);
    dashboardRenderedToolsRef.current.clear();
    dashboardCalledToolsRef.current.clear();
    seenDashboardPipelineStagesRef.current.clear();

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

    // Wrap handler to pass query sequence - prevents stale Q1 results appearing in Q2
    const wrappedSupervisorStream = (event: SupervisorStreamEvent) => handleDashboardSupervisorStream(event, thisDashboardQuerySequence);

    // Call FAQ API with dashboard-specific callbacks including supervisor stream for progressive rendering
    try {
      console.log('[DASHBOARD_FAQ_QUEUE] Calling executeFaqById with faqId:', faqId, 'sessionId:', currentSessionId);
      const response = await executeFaqById(faqId, currentSessionId, 0, handleDashboardPipelineProgress, wrappedSupervisorStream, handleDashboardAgentThinking);

      // Check if this response is still for the current query (not stale from Q1 when Q2 is active)
      if (thisDashboardQuerySequence !== dashboardQuerySequenceRef.current) {
        console.log('[DASHBOARD_FAQ_QUEUE] Ignoring stale response from query', thisDashboardQuerySequence, '- current is', dashboardQuerySequenceRef.current);
        return;
      }

      if (response.success && response.data) {
        // Only update queryResult if progressive rendering didn't already do it
        setQueryResult(prev => {
          if (!prev || !prev.data) {
            return response;
          }
          // Merge any missing data from final response
          return {
            ...response,
            data: {
              ...response.data,
              sqlQuery: prev.data.sqlQuery || response.data.sqlQuery,
              tableData: prev.data.tableData || response.data.tableData,
              summary: {
                ...response.data.summary,
                ...prev.data.summary
              }
            }
          };
        });
        setApiError(null);
        setIsAnimating(false);
        setDashboardAppState('results');
        setDashboardCurrentThinking(''); // Clear thinking text when FAQ completes

        // Mark all tabs as complete (in case progressive rendering missed any)
        setDashboardTabStates(prev => ({
          query: { ...prev.query, status: 'complete' },
          data: { ...prev.data, status: 'complete' },
          visualization: { ...prev.visualization, status: 'complete' },
          insights: { ...prev.insights, status: 'complete' }
        }));

        // Mark pending/running pipeline steps as completed
        setDashboardSteps(prevSteps => prevSteps.map(step =>
          (step.status === 'pending' || step.status === 'running')
            ? { ...step, status: 'completed' as const }
            : step
        ));

        // Extract metrics
        if (response.agent_metrics_combined) {
          const metrics = extractMetricsFromAgentMetrics(response.agent_metrics_combined);
          setAccumulatedSessionMetrics(prev => ({
            ...metrics,
            questionsAsked: prev.questionsAsked + 1,
          }));
        } else {
          setAccumulatedSessionMetrics(prev => ({
            ...prev,
            questionsAsked: prev.questionsAsked + 1,
          }));
        }
      } else {
        throw new Error(response.error || 'Failed to execute FAQ query');
      }
    } catch (error) {
      console.error('[DASHBOARD_FAQ_QUEUE] FAQ execution error:', error);
      const errorMessage = handleApiError(error);
      setApiError(errorMessage);
      setIsLoading(false);
      setIsAnimating(false);
      setDashboardAppState('empty');
      setShowDashboardOutputCard(false);
      clearAllTimers();
      throw error; // Re-throw to be caught by queue processor
    }
  };

  const handleFaqClick = async (questionId: string, questionText: string) => {
    // Check if we're in conversation mode
    if (viewMode === 'conversation') {
      // Add FAQ to conversation queue for sequential processing
      // This ensures FAQs are processed in order with other queries
      const shouldQueue = conversationQueueRef.current.length > 0 || isProcessingQueueRef.current;

      if (shouldQueue) {
        // Queue is not empty or processing - add to queue (message will show on first pipeline_progress)
        conversationQueueRef.current.push({
          query: questionText,
          messageShown: false,
          skipSaveToRecent: true,
          isFaq: true,
          faqId: questionId
        });
        setQueuedQuestions(conversationQueueRef.current.map(q => q.query));
        console.log(`[FAQ_QUEUE] Queued FAQ: "${questionText.substring(0, 50)}..." (queue length: ${conversationQueueRef.current.length})`);
      } else {
        // Queue is empty - show message immediately and process
        addConversationMessage('user', questionText);
        conversationQueueRef.current.push({
          query: questionText,
          messageShown: true,
          skipSaveToRecent: true,
          isFaq: true,
          faqId: questionId
        });
        console.log(`[FAQ_QUEUE] Added FAQ to queue: "${questionText.substring(0, 50)}..."`);
      }

      // Process the queue
      processConversationQueue();
      return;
    }

    // Dashboard mode - use queue for sequential processing
    // This ensures FAQs are processed in order with other queries
    const shouldQueueDashboard = dashboardQueueRef.current.length > 0 || isDashboardProcessingQueueRef.current;

    // Clear input field immediately
    setQuery('');

    if (shouldQueueDashboard) {
      // Add to dashboard queue
      dashboardQueueRef.current.push({ query: questionText, isFaq: true, faqId: questionId });
      setQueuedQuestions(dashboardQueueRef.current.map(q => q.query));
      console.log(`[DASHBOARD_FAQ_QUEUE] Queued FAQ: "${questionText.substring(0, 50)}..." (queue length: ${dashboardQueueRef.current.length})`);
      return;
    }

    // Not queued - add to queue and process
    dashboardQueueRef.current.push({ query: questionText, isFaq: true, faqId: questionId });
    console.log(`[DASHBOARD_FAQ_QUEUE] Added FAQ to queue: "${questionText.substring(0, 50)}..."`);
    processDashboardQueue();
  };

  const handleRecentQueryClick = async (recentQuery: RecentQuery) => {
    // Recent queries from backend only have question_text, not full results
    // So we need to execute the query again to get the results
    setIsViewingRecentQuery(false); // We're executing it, so show pipeline
    // Pass skipSaveToRecent=true to avoid re-saving an already saved recent query
    await executeQuery(recentQuery.question_text, false, true);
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
      const response = await executeFaqById(questionId, currentSessionId, 0, handlePipelineProgress, undefined, handleAgentThinking);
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
        // Skip Query and Data if already added progressively via pipeline_progress
        setTimeout(() => {
          try {
            // Only add Query message if not already added progressively
            if (!conversationProgressiveRef.current.queryAdded) {
              addConversationMessage('assistant-query', 'Query', { sql: response.data.sqlQuery || '' });
            } else {
              console.log('[FAQ_RESPONSE] Skipping Query message - already added progressively');
            }
          } catch (error) {
            console.error('Error adding query message:', error);
          }
        }, 150);

        setTimeout(() => {
          try {
            // Only add Data message if not already added progressively
            if (!conversationProgressiveRef.current.dataAdded) {
              // Pass both raw and converted data - raw for full table, converted for summary
              // Also pass KPIs from visualization for display
              const rawTableData = response.data.tableData || [];
              addConversationMessage('assistant-data', 'Data', {
                tableData: rawTableData,  // Full raw data for table display
                convertedData: conversationData,  // Converted format for summary view
                kpis: response.data.visualization?.kpis || []  // KPIs for summary display
              });
            } else {
              console.log('[FAQ_RESPONSE] Skipping Data message - already added progressively');
            }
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
        isModeSwitchDisabled={dashboardAppState === 'tracing' || dashboardAppState === 'running' || isProcessingConversation || isAnimating || queuedQuestions.length > 0}
        queuedQuestions={queuedQuestions}
        onCancelQueuedQuestion={handleCancelQueuedQuestion}
      />

      {/* Render content based on view mode */}
      {viewMode === 'dashboard' ? (
        <DashboardView
          appState={dashboardAppState}
          query={query}
          currentQuery={dashboardCurrentQuery}
          queryResult={queryResult}
          apiError={apiError}
          sessionLogs={dashboardSessionLogs}
          isAnimating={isAnimating}
          isViewingRecentQuery={isViewingRecentQuery}
          sessionKey={sessionKey}
          savedQueries={savedQueries}
          recentQueries={recentQueries}
          faqQueries={faqQueries}
          systemMetrics={systemMetrics}
          sessionMetrics={sessionMetrics}
          infrastructureSpend={infrastructureSpend}
          steps={dashboardSteps}
          triggeredStepIds={new Set(dashboardTriggeredStepIds)}
          thinkingText={dashboardCurrentThinking}
          showPipelineProgress={showPipelineProgress}
          tabStates={dashboardTabStates}
          showOutputCard={showDashboardOutputCard}
          onQueryChange={setQuery}
          onQuerySubmit={handleQuerySubmit}
          onRetry={handleRetry}
          onFaqClick={handleFaqClick}
          onRecentQueryClick={handleRecentQueryClick}
          onSaveQuery={handleSaveQuery}
          onDeleteSavedQuery={handleDeleteSavedQuery}
          onPipelineProgress={handleDashboardPipelineProgress}
        />
      ) : (
        <ConversationView
          query={query}
          currentQuery={currentQuery}
          conversation={conversation}
          isProcessingConversation={isProcessingConversation}
          sessionLogs={sessionLogs}
          thinkingText={currentThinking}
          conversationSessionKey={conversationSessionKey}
          savedQueries={savedQueries}
          recentQueries={recentQueries}
          faqQueries={faqQueries}
          systemMetrics={systemMetrics}
          sessionMetrics={sessionMetrics}
          infrastructureSpend={infrastructureSpend}
          steps={steps}
          showPipelineProgress={showPipelineProgress}
          onQueryChange={setQuery}
          onQuerySubmit={handleQuerySubmit}
          onRetry={handleRetry}
          onFaqClick={handleFaqClick}
          onRecentQueryClick={handleRecentQueryClick}
          onDeleteSavedQuery={handleDeleteSavedQuery}
          onPipelineProgress={handlePipelineProgress}
          onSaveConversation={saveConversation}
          onClearConversation={clearConversation}
          onMessageDisplayed={handleMessageDisplayed}
        />
      )}
    </div>
  );
}