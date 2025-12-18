import { Card } from "./ui/card";
import { CheckCircle, Loader2, Clock, AlertTriangle } from "lucide-react";

export interface ExecutionStep {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'completed' | 'error' | 'skipped';
}

interface ExecutionStepperProps {
  steps: ExecutionStep[];
  isVisible: boolean;
  isCompleted?: boolean;
  compact?: boolean;
}

export function ExecutionStepper({ steps, isVisible, isCompleted = false, compact = false }: ExecutionStepperProps) {
  if (!isVisible) return null;

  const getStepIcon = (step: ExecutionStep) => {
    switch (step.status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-400" />;
      case 'running':
        return <Loader2 className="w-4 h-4 text-primary animate-spin" />;
      case 'error':
        return <div className="w-4 h-4 rounded-full bg-red-500 flex items-center justify-center">!</div>;
      case 'skipped':
        return <AlertTriangle className="w-4 h-4 text-yellow-400" />;
      default:
        return <Clock className="w-4 h-4 text-muted-foreground" />;
    }
  };

  const getStepColor = (step: ExecutionStep) => {
    switch (step.status) {
      case 'completed':
        return 'text-green-400';
      case 'running':
        return 'text-primary';
      case 'error':
        return 'text-red-400';
      case 'skipped':
        return 'text-yellow-400';
      default:
        return 'text-muted-foreground';
    }
  };

  if (compact) {
    return (
      <div className="space-y-2">
        <div className="flex flex-wrap gap-2">
          {steps.map((step, index) => (
            <div key={step.id} className="flex items-center gap-2">
              {getStepIcon(step)}
              <span className={`text-sm ${getStepColor(step)}`}>
                {step.label}
              </span>
              {index < steps.length - 1 && (
                <span className="text-muted-foreground mx-1">→</span>
              )}
            </div>
          ))}
        </div>
        
        {isCompleted && (
          <div className="text-xs text-green-400 flex items-center gap-1">
            <CheckCircle className="w-3 h-3" />
            Pipeline completed successfully
          </div>
        )}
      </div>
    );
  }

  return (
    <Card className="p-6 bg-card/40 backdrop-blur-sm border-border/30">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-medium">Query Execution Pipeline</h3>
        {isCompleted && (
          <div className="flex items-center gap-2 text-green-400">
            <CheckCircle className="w-4 h-4" />
            <span className="text-sm">Completed</span>
          </div>
        )}
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {steps.map((step, index) => (
          <div key={step.id} className="flex flex-col items-center text-center space-y-2">
            <div className="relative">
              {getStepIcon(step)}
              {index < steps.length - 1 && (
                <div className="absolute left-6 top-2 w-12 h-px bg-border hidden xl:block" />
              )}
            </div>
            <div>
              <p className={`text-sm font-medium ${getStepColor(step)}`}>
                {step.label}
              </p>
              {step.status === 'running' && (
                <p className="text-xs text-muted-foreground mt-1">Processing...</p>
              )}
              {step.status === 'completed' && (
                <p className="text-xs text-green-400 mt-1">Done</p>
              )}
              {step.status === 'skipped' && (
                <p className="text-xs text-yellow-400 mt-1">Skipped</p>
              )}
            </div>
          </div>
        ))}
      </div>
      
      <div className="mt-4 w-full bg-muted rounded-full h-2">
        <div 
          className="bg-primary h-2 rounded-full transition-all duration-500 ease-out"
          style={{ 
            width: `${(steps.filter(s => s.status === 'completed' || s.status === 'skipped').length / steps.length) * 100}%` 
          }}
        />
      </div>
    </Card>
  );
}