import { Loader2, Check } from "lucide-react";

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
}: ThinkingIndicatorProps) {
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

      {/* All stages in small italicized text with status indicators */}
      <div className="space-y-1.5 pl-1">
        {logs.length === 0 ? (
          <p className="text-sm italic text-muted-foreground">
            Processing your request...
          </p>
        ) : (
          logs.map((log) => (
            <div key={log.id} className="flex items-center gap-2">
              {log.status === 'running' ? (
                <Loader2 className="w-3 h-3 animate-spin text-primary flex-shrink-0" />
              ) : log.status === 'completed' ? (
                <Check className="w-3 h-3 text-green-500 flex-shrink-0" />
              ) : (
                <div className="w-3 h-3 rounded-full border border-muted-foreground/30 flex-shrink-0" />
              )}
              <span className="text-sm italic text-muted-foreground">
                {log.message}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
