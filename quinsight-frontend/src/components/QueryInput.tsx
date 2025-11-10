import { Search, Play, RotateCcw } from "lucide-react";
import { Button } from "./ui/button";

interface QueryInputProps {
  onSubmit: (query: string) => void;
  onRetry?: () => void;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  currentQuery?: string;
}

export function QueryInput({ onSubmit, onRetry, value, onChange, disabled, currentQuery }: QueryInputProps) {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (value.trim()) {
      onSubmit(value.trim());
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (value.trim()) {
        onSubmit(value.trim());
      }
    }
  };

  const handleRetry = () => {
    if (onRetry) {
      onRetry();
    }
  };

  const showRetryButton = currentQuery && onRetry;

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="relative">
        <div className="absolute left-4 top-1/2 transform -translate-y-1/2">
          <Search className="w-5 h-5 text-muted-foreground" />
        </div>
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="e.g., Revenue for last 4 weeks"
          disabled={disabled}
          className={`w-full h-14 pl-12 ${showRetryButton ? 'pr-28' : 'pr-16'} bg-input border border-border rounded-lg text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent disabled:opacity-50`}
        />
        <div className="absolute right-2 top-1/2 transform -translate-y-1/2 flex items-center gap-2">
          {showRetryButton && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleRetry}
              disabled={disabled}
              className="h-10 px-3"
              title="Retry current query"
            >
              <RotateCcw className="w-4 h-4" />
            </Button>
          )}
          <Button
            type="submit"
            size="sm"
            disabled={!value.trim() || disabled}
            className="h-10 px-3"
          >
            <Play className="w-4 h-4" />
          </Button>
        </div>
      </div>
    </form>
  );
}