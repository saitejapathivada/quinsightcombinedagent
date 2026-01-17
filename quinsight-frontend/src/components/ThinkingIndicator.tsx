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
  const previousTextRef = useRef("");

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

  return (
    <div className="opacity-70">
      {/* Header with thinking status - off-white/transparent */}
      <div className="flex items-center gap-1 mb-2">
        <span className="text-base text-muted-foreground/60">
          Thinking
          {isProcessing && currentStep && (
            <span className="text-muted-foreground/50">... {currentStep.message}</span>
          )}
        </span>
        {isProcessing && (
          <Loader2 className="w-4 h-4 animate-spin text-muted-foreground/50 ml-1" />
        )}
        {!isProcessing && logs.length > 0 && (
          <CheckCircle className="w-4 h-4 text-green-500/60 ml-1" />
        )}
      </div>

      {/* Always visible content - logs and thinking text in off-white */}
      <div className="pl-4 border-l-2 border-muted-foreground/20 space-y-1">
        {logs.map((log) => (
          <div key={log.id} className="flex items-center gap-2 text-sm text-muted-foreground/50">
            {log.status === 'completed' ? (
              <CheckCircle className="w-3 h-3 text-green-500/50 flex-shrink-0" />
            ) : log.status === 'running' ? (
              <Loader2 className="w-3 h-3 animate-spin text-muted-foreground/50 flex-shrink-0" />
            ) : (
              <div className="w-3 h-3 rounded-full border border-muted-foreground/20 flex-shrink-0" />
            )}
            <span className="italic">{log.message}</span>
            {log.duration && (
              <span className="text-xs text-muted-foreground/40">
                ({formatDuration(log.duration)})
              </span>
            )}
          </div>
        ))}
        {displayedText && (
          <p className="text-sm italic text-muted-foreground/50 mt-2 whitespace-pre-wrap">
            {displayedText}
            {isProcessing && displayedText.length < thinkingText.length && (
              <span className="inline-block w-1 h-4 bg-muted-foreground/30 animate-pulse ml-0.5" />
            )}
          </p>
        )}
        {logs.length === 0 && !displayedText && isProcessing && (
          <p className="text-sm italic text-muted-foreground/50">Processing...</p>
        )}
      </div>
    </div>
  );
}
