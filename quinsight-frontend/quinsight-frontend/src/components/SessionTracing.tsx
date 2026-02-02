import { useState, useEffect, useRef } from "react";
import { Card } from "./ui/card";
import { Loader2, CheckCircle, Clock } from "lucide-react";

export interface LogEntry {
  id: string;
  message: string;
  status: 'running' | 'completed' | 'pending';
  duration?: number;
  timestamp: Date;
}

interface SessionTracingProps {
  isVisible: boolean;
  query: string;
  onLogsComplete: () => void;
  shouldStop?: boolean;
  logs?: LogEntry[];  // Optional logs prop for real-time backend logs
}

const generateLogEntries = (_query: string): Omit<LogEntry, 'timestamp'>[] => [
  {
    id: '1',
    message: 'Understanding the question...',
    status: 'pending' as const,
    duration: 0.3
  },
  {
    id: '2', 
    message: 'Analyzing query intent and extracting key entities...',
    status: 'pending' as const,
    duration: 0.2
  },
  {
    id: '3',
    message: 'Applying data governance and security guardrails...',
    status: 'pending' as const,
    duration: 0.15
  },
  {
    id: '4',
    message: 'Finding relevant data sources and schemas...',
    status: 'pending' as const,
    duration: 0.4
  },
  {
    id: '5',
    message: 'Generating optimized SQL query...',
    status: 'pending' as const,
    duration: 0.3
  },
  {
    id: '6',
    message: 'Executing query against data warehouse...',
    status: 'pending' as const,
    duration: 0.5
  },
  {
    id: '7',
    message: 'Processing results and generating insights...',
    status: 'pending' as const,
    duration: 0.35
  },
  {
    id: '8',
    message: 'Formatting final response...',
    status: 'pending' as const,
    duration: 0.2
  }
];

export function SessionTracing({ isVisible, query, onLogsComplete, shouldStop = false, logs: externalLogs }: SessionTracingProps) {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [currentLogIndex, setCurrentLogIndex] = useState(-1);
  const [hasCompleted, setHasCompleted] = useState(false);
  const [currentQuery, setCurrentQuery] = useState('');
  
  // Use refs to track timeouts for cleanup
  const timeoutRefs = useRef<Set<NodeJS.Timeout>>(new Set());

  const clearAllTimeouts = () => {
    timeoutRefs.current.forEach(timeout => clearTimeout(timeout));
    timeoutRefs.current.clear();
  };

  // Reset state when query changes (new query started)
  useEffect(() => {
    if (query !== currentQuery && query) {
      setCurrentQuery(query);
      setHasCompleted(false);
      setCurrentLogIndex(-1);
      // Always clear logs immediately when query changes
      // (since we're using external logs from backend, old logs should be cleared)
      setLogs([]);
      clearAllTimeouts();
    }
  }, [query, currentQuery]);

  // Handle external logs from backend (real-time pipeline progress)
  useEffect(() => {
    // If external logs prop is provided (even if empty array), use it
    if (externalLogs !== undefined) {
      if (externalLogs.length === 0) {
        // Clear logs when external logs is empty array (new query started)
        setLogs([]);
        setCurrentLogIndex(-1);
        setHasCompleted(false);
        clearAllTimeouts();
      } else {
        // Use logs from props (real-time from backend)
        setLogs(externalLogs);
        
        // Find the highest index of completed/running logs
        const runningIndex = externalLogs.findIndex(log => log.status === 'running');
        const lastCompletedIndex = externalLogs
          .map((log, idx) => log.status === 'completed' ? idx : -1)
          .filter(idx => idx >= 0)
          .pop();
        
        // Set current index to running log, or last completed if no running log
        const activeIndex = runningIndex >= 0 ? runningIndex : (lastCompletedIndex ?? -1);
        setCurrentLogIndex(activeIndex);
        
        // Mark as completed if all logs are completed
        if (externalLogs.every(log => log.status === 'completed')) {
          setHasCompleted(true);
          onLogsComplete();
        } else {
          setHasCompleted(false);
        }
      }
    }
  }, [externalLogs, onLogsComplete]);

  // Fallback to generated logs if no external logs provided (backward compatibility)
  useEffect(() => {
    // Skip if external logs prop is provided at all (even if empty)
    // Only use generated logs if externalLogs is undefined (not provided)
    if (externalLogs !== undefined) {
      return;
    }

    // Don't clear logs when not visible - preserve them for user review
    if (!isVisible) {
      clearAllTimeouts();
      return;
    }

    // Don't restart if already completed for this query
    if (hasCompleted && query === currentQuery) {
      return;
    }

    // Only start new animation if we have a query and haven't completed
    if (!query || hasCompleted) {
      return;
    }

    // Initialize logs for new query (fallback behavior)
    const initialLogs = generateLogEntries(query).map(log => ({
      ...log,
      timestamp: new Date()
    }));
    setLogs(initialLogs);
    setCurrentLogIndex(0);

    // Process logs sequentially
    let logIndex = 0;
    let isProcessing = true;

    const processNextLog = () => {
      if (!isProcessing || shouldStop || logIndex >= initialLogs.length) {
        if (logIndex >= initialLogs.length) {
          setHasCompleted(true);
          onLogsComplete();
        }
        return;
      }

      // Set current log to running
      setLogs(prevLogs => 
        prevLogs.map((log, index) => 
          index === logIndex 
            ? { ...log, status: 'running', timestamp: new Date() }
            : log
        )
      );

      // After duration, mark as completed and move to next
      const completionTimeout = setTimeout(() => {
        if (!isProcessing || shouldStop) return;

        setLogs(prevLogs => 
          prevLogs.map((log, index) => 
            index === logIndex 
              ? { ...log, status: 'completed', timestamp: new Date() }
              : log
          )
        );

        logIndex++;
        setCurrentLogIndex(logIndex);
        
        if (logIndex < initialLogs.length && !shouldStop) {
          const nextLogTimeout = setTimeout(() => {
            if (isProcessing && !shouldStop) {
              processNextLog();
            }
          }, 100);
          timeoutRefs.current.add(nextLogTimeout);
        } else {
          setHasCompleted(true);
          onLogsComplete();
        }
      }, (initialLogs[logIndex]?.duration || 1) * 1000);

      timeoutRefs.current.add(completionTimeout);
    };

    processNextLog();

    // Cleanup function
    return () => {
      isProcessing = false;
      clearAllTimeouts();
    };
  }, [isVisible, query, onLogsComplete, shouldStop, hasCompleted, currentQuery, externalLogs]);

  // Stop animations when shouldStop changes but keep content
  useEffect(() => {
    if (shouldStop) {
      clearAllTimeouts();
      // Mark all remaining logs as completed but don't clear them
      setLogs(prevLogs => 
        prevLogs.map(log => 
          log.status === 'running' || log.status === 'pending'
            ? { ...log, status: 'completed', timestamp: new Date() }
            : log
        )
      );
      setHasCompleted(true);
    }
  }, [shouldStop]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      clearAllTimeouts();
    };
  }, []);

  // Don't render if not visible
  if (!isVisible) return null;
  
  // If using external logs and we have no logs yet, show empty panel
  // (This happens when new query starts and sessionLogs is cleared)
  // Don't show any messages, just empty panel waiting for live messages
  if (externalLogs !== undefined && logs.length === 0) {
    return (
      <Card className="p-4 bg-card/50 border-border/50">
        <div className="flex items-center gap-2 mb-3">
          <div className="w-2 h-2 rounded-full bg-primary animate-pulse"></div>
          <h3 className="text-sm font-medium text-foreground">
            AI Assistant Session
          </h3>
        </div>
        <div className="space-y-2 max-h-32 overflow-y-auto">
          {/* Empty - waiting for live messages from backend */}
        </div>
      </Card>
    );
  }
  
  // Don't render if no logs exist (fallback for generated logs case)
  if (logs.length === 0) return null;

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString('en-US', { 
      hour12: false, 
      hour: '2-digit', 
      minute: '2-digit', 
      second: '2-digit' 
    });
  };

  const formatDuration = (duration: number) => {
    // Duration is in seconds, convert to milliseconds if less than 1 second
    if (duration < 1) {
      return `${Math.round(duration * 1000)}ms`;
    }
    // If greater than 1 second, show in seconds with decimal precision
    return `${duration.toFixed(1)}s`;
  };

  return (
    <Card className="p-4 bg-card/50 border-border/50">
      <div className="flex items-center gap-2 mb-3">
        <div className={`w-2 h-2 rounded-full ${
          hasCompleted || shouldStop ? 'bg-green-400' : 'bg-primary animate-pulse'
        }`}></div>
        <h3 className="text-sm font-medium text-foreground">
          AI Assistant Session {hasCompleted || shouldStop ? '- Completed' : ''}
        </h3>
      </div>
      
      <div className="space-y-2 max-h-32 overflow-y-auto">
        {logs.map((log, index) => {
          // For external logs, show all logs with appropriate opacity based on status
          // For generated logs, use currentLogIndex for opacity control
          const shouldShowFully = externalLogs && externalLogs.length > 0
            ? log.status !== 'pending' // Show all non-pending logs fully when using external logs
            : index <= currentLogIndex; // Use index-based opacity for generated logs
          
          return (
          <div 
            key={log.id} 
            className={`flex items-start gap-3 text-sm transition-opacity duration-300 ${
              shouldShowFully ? 'opacity-100' : 'opacity-40'
            }`}
          >
            <div className="flex-shrink-0 mt-0.5">
              {log.status === 'running' && !shouldStop && !hasCompleted ? (
                <Loader2 className="w-3 h-3 animate-spin text-primary" />
              ) : log.status === 'completed' || shouldStop || hasCompleted ? (
                <CheckCircle className="w-3 h-3 text-green-400" />
              ) : (
                <Clock className="w-3 h-3 text-muted-foreground" />
              )}
            </div>
            
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className={`${
                  log.status === 'completed' || shouldStop || hasCompleted
                    ? 'text-foreground' 
                    : log.status === 'running'
                    ? 'text-primary'
                    : 'text-muted-foreground'
                }`}>
                  {log.message}
                </span>
                {(log.status === 'completed' || shouldStop || hasCompleted) && log.duration && (
                  <span className="text-xs text-green-400 bg-green-400/10 px-1.5 py-0.5 rounded">
                    {formatDuration(log.duration)}
                  </span>
                )}
              </div>
            </div>
            
            <span className="text-xs text-muted-foreground flex-shrink-0">
              {formatTime(log.timestamp)}
            </span>
          </div>
          );
        })}
      </div>
    </Card>
  );
}