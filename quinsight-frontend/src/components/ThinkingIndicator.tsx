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
  const [currentLineIndex, setCurrentLineIndex] = useState(0);
  const [sentences, setSentences] = useState<string[]>([]);
  const previousTextRef = useRef("");

  // Parse sentences when thinkingText changes
  useEffect(() => {
    if (!thinkingText) {
      setSentences([]);
      setCurrentLineIndex(0);
      previousTextRef.current = "";
      return;
    }

    // If text changed completely, reset
    if (thinkingText !== previousTextRef.current) {
      // Split text into sentences (by period followed by space, or newlines)
      const allSentences = thinkingText
        .split(/(?<=\.)\s+|(?<=\n)/)
        .map(s => s.trim())
        .filter(s => s.length > 0);

      setSentences(allSentences);
      setCurrentLineIndex(0);
      previousTextRef.current = thinkingText;
    }
  }, [thinkingText]);

  // Cycle through sentences one at a time (replacing, not accumulating)
  useEffect(() => {
    if (sentences.length === 0) return;

    // If we haven't shown all sentences yet, advance to the next one
    if (currentLineIndex < sentences.length - 1) {
      const timer = setTimeout(() => {
        setCurrentLineIndex(prev => prev + 1);
      }, 1500); // Show each sentence for 1.5 seconds before replacing

      return () => clearTimeout(timer);
    }
  }, [currentLineIndex, sentences.length]);

  if (!isVisible) return null;

  const currentSentence = sentences[currentLineIndex] || "";
  const hasMoreSentences = currentLineIndex < sentences.length - 1;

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

      {/* Show current sentence (replaces previous, not stacking) */}
      <div className="pl-4 border-l-2 border-muted-foreground/20">
        <p className="text-sm italic text-muted-foreground">
          {currentSentence || "Processing your request..."}
          {isProcessing && hasMoreSentences && (
            <span className="inline-block w-1 h-4 bg-muted-foreground/30 animate-pulse ml-0.5" />
          )}
        </p>
      </div>
    </div>
  );
}
