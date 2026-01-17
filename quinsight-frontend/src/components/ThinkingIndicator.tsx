import { useState, useEffect, useRef } from "react";
import { Loader2, CheckCircle } from "lucide-react";

export interface ThinkingStep {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'completed';
}

export interface ThinkingLogEntry {
  id: string;
  message: string;
  status: 'running' | 'completed' | 'pending';
  duration?: number;
  timestamp: Date;
}

interface ThinkingIndicatorProps {
  isVisible: boolean;
  isProcessing: boolean;
  logs: ThinkingLogEntry[];
  thinkingText?: string;
}

export function ThinkingIndicator({
  isVisible,
  isProcessing,
  logs,
  thinkingText = ""
}: ThinkingIndicatorProps) {
  const [displayedText, setDisplayedText] = useState("");
  const [elapsedTime, setElapsedTime] = useState(0);
  const previousTextRef = useRef("");
  const startTimeRef = useRef<number | null>(null);

  // Track elapsed time while processing
  useEffect(() => {
    if (isProcessing) {
      if (!startTimeRef.current) {
        startTimeRef.current = Date.now();
      }

      const timer = setInterval(() => {
        if (startTimeRef.current) {
          setElapsedTime(Math.floor((Date.now() - startTimeRef.current) / 1000));
        }
      }, 1000);

      return () => clearInterval(timer);
    } else {
      startTimeRef.current = null;
      setElapsedTime(0);
    }
  }, [isProcessing]);

  // Typewriter effect for thinking text
  useEffect(() => {
    if (!thinkingText) {
      setDisplayedText("");
      previousTextRef.current = "";
      return;
    }

    // If new text is longer than what we've shown, continue typing from where we left off
    if (thinkingText.startsWith(previousTextRef.current) || thinkingText.length > displayedText.length) {
      const startIndex = displayedText.length;

      if (startIndex < thinkingText.length) {
        const timer = setTimeout(() => {
          setDisplayedText(thinkingText.slice(0, startIndex + 1));
        }, 15);

        return () => clearTimeout(timer);
      }
    } else if (!thinkingText.startsWith(displayedText.slice(0, Math.min(displayedText.length, thinkingText.length)))) {
      // Text changed completely, reset
      setDisplayedText("");
    }

    previousTextRef.current = thinkingText;
  }, [thinkingText, displayedText]);

  if (!isVisible) return null;

  // Get current running step
  const currentStep = logs.find(log => log.status === 'running');

  // Format duration nicely
  const formatDuration = (seconds?: number) => {
    if (!seconds) return '';
    if (seconds < 1) return `${Math.round(seconds * 1000)}ms`;
    return `${seconds.toFixed(1)}s`;
  };

  // Format elapsed time
  const formatElapsed = (seconds: number) => {
    if (seconds < 60) return `${seconds}s`;
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}m ${secs}s`;
  };

  return (
    <div>
      {/* Header with thinking status */}
      <div className="flex items-center gap-1 mb-2">
        <span className="text-base text-muted-foreground">
          Thinking
          {isProcessing && currentStep && (
            <span className="text-muted-foreground/70">... {currentStep.message}</span>
          )}
        </span>
        {isProcessing && (
          <>
            <Loader2 className="w-4 h-4 animate-spin text-muted-foreground ml-1" />
            {elapsedTime > 0 && (
              <span className="text-xs text-muted-foreground/60 ml-1">
                ({formatElapsed(elapsedTime)})
              </span>
            )}
          </>
        )}
        {!isProcessing && logs.length > 0 && (
          <CheckCircle className="w-4 h-4 text-green-500 ml-1" />
        )}
      </div>

      {/* Always visible content - logs and thinking text */}
      <div className="pl-4 border-l-2 border-muted-foreground/30 space-y-1">
        {logs.map((log) => (
          <div key={log.id} className="flex items-center gap-2 text-sm text-muted-foreground/80">
            {log.status === 'completed' ? (
              <CheckCircle className="w-3 h-3 text-green-500 flex-shrink-0" />
            ) : log.status === 'running' ? (
              <Loader2 className="w-3 h-3 animate-spin flex-shrink-0" />
            ) : (
              <div className="w-3 h-3 rounded-full border border-muted-foreground/30 flex-shrink-0" />
            )}
            <span className="italic">{log.message}</span>
            {log.duration && (
              <span className="text-xs text-muted-foreground/60">
                ({formatDuration(log.duration)})
              </span>
            )}
          </div>
        ))}
        {displayedText && (
          <p className="text-sm italic text-muted-foreground/70 mt-2 whitespace-pre-wrap">
            {displayedText}
            {isProcessing && displayedText.length < thinkingText.length && (
              <span className="inline-block w-1 h-4 bg-muted-foreground/50 animate-pulse ml-0.5" />
            )}
          </p>
        )}
        {logs.length === 0 && !displayedText && isProcessing && (
          <p className="text-sm italic text-muted-foreground/70">Processing...</p>
        )}
      </div>
    </div>
  );
}
