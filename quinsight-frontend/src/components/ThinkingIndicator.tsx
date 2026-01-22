import { useState, useEffect, useRef } from "react";
import { Loader2 } from "lucide-react";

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
  thinkingText?: string; // Streaming reasoning text from supervisor
}

export function ThinkingIndicator({
  isVisible,
  isProcessing,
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
        }, 15); // Fast typewriter speed

        return () => clearTimeout(timer);
      }
    } else if (!thinkingText.startsWith(displayedText.slice(0, Math.min(displayedText.length, thinkingText.length)))) {
      // Text changed completely, reset
      setDisplayedText("");
    }

    previousTextRef.current = thinkingText;
  }, [thinkingText, displayedText]);

  if (!isVisible) return null;

  return (
    <div>
      {/* Header: "Thinking" with circular loading spinner */}
      <div className="flex items-center gap-2 mb-2">
        <span className="text-base font-medium text-foreground">
          Thinking
        </span>
        {isProcessing && (
          <Loader2 className="w-4 h-4 animate-spin text-primary" />
        )}
      </div>

      {/* Streaming reasoning text with typewriter effect */}
      <div className="pl-4 border-l-2 border-muted-foreground/20">
        {displayedText ? (
          <p className="text-sm italic text-muted-foreground whitespace-pre-wrap">
            {displayedText}
            {isProcessing && displayedText.length < thinkingText.length && (
              <span className="inline-block w-1 h-4 bg-muted-foreground/30 animate-pulse ml-0.5" />
            )}
          </p>
        ) : (
          <p className="text-sm italic text-muted-foreground">
            Processing your request...
          </p>
        )}
      </div>
    </div>
  );
}
