import { Card } from "./ui/card";
import { CheckCircle, Loader2, Circle, AlertCircle, XCircle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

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

  // Calculate progress percentage
  const completedCount = steps.filter(s => s.status === 'completed' || s.status === 'skipped').length;
  const progress = (completedCount / steps.length) * 100;

  // Get icon based on status
  const getStepIcon = (status: ExecutionStep['status']) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-6 h-6 text-green-400" />;
      case 'running':
        return <Loader2 className="w-6 h-6 text-primary animate-spin" />;
      case 'error':
        return <XCircle className="w-6 h-6 text-red-400" />;
      case 'skipped':
        return <AlertCircle className="w-6 h-6 text-yellow-400" />;
      default:
        return <Circle className="w-6 h-6 text-muted-foreground" />;
    }
  };

  // Get text color based on status
  const getStepColor = (status: ExecutionStep['status']) => {
    switch (status) {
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

  // Get status text
  const getStatusText = (status: ExecutionStep['status']) => {
    switch (status) {
      case 'completed':
        return 'Done';
      case 'running':
        return 'Processing...';
      case 'error':
        return 'Error';
      case 'skipped':
        return 'Skipped';
      default:
        return 'Pending';
    }
  };

  // Animation variants for icon
  const iconVariants = {
    initial: { scale: 0, opacity: 0 },
    animate: {
      scale: 1,
      opacity: 1,
      transition: { type: "spring" as const, stiffness: 300, damping: 20 }
    },
    exit: {
      scale: 0,
      opacity: 0,
      transition: { duration: 0.15 }
    }
  };

  // Compact mode (for conversation view)
  if (compact) {
    return (
      <div className="space-y-2">
        <div className="flex flex-wrap gap-4">
          {steps.map((step, index) => (
            <div key={step.id} className="flex items-center gap-2">
              {getStepIcon(step.status)}
              <span className={`text-sm ${getStepColor(step.status)}`}>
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

  // Dashboard mode with clean design
  return (
    <Card className="p-6 bg-card/40 backdrop-blur-sm border-border/30">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-medium">Query Execution Pipeline</h3>
        <AnimatePresence>
          {isCompleted && (
            <motion.div
              className="flex items-center gap-2 text-green-400"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.3 }}
            >
              <CheckCircle className="w-5 h-5" />
              <span className="text-sm font-medium">Completed</span>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Steps container - simple horizontal layout */}
      <div className="flex justify-between items-start px-4">
        {steps.map((step, index) => (
          <motion.div
            key={step.id}
            className="flex flex-col items-center text-center"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05, duration: 0.3 }}
          >
            {/* Icon */}
            <AnimatePresence mode="wait">
              <motion.div
                key={step.status}
                variants={iconVariants}
                initial="initial"
                animate="animate"
                exit="exit"
              >
                {getStepIcon(step.status)}
              </motion.div>
            </AnimatePresence>

            {/* Label */}
            <p className={`text-sm font-medium mt-2 ${getStepColor(step.status)}`}>
              {step.label}
            </p>

            {/* Status text */}
            <motion.p
              className={`text-xs mt-1 ${getStepColor(step.status)}`}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.2 }}
            >
              {getStatusText(step.status)}
            </motion.p>
          </motion.div>
        ))}
      </div>

      {/* Progress bar */}
      <div className="mt-6 w-full bg-muted rounded-full h-2 overflow-hidden">
        <motion.div
          className="bg-primary h-2 rounded-full"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        />
      </div>
    </Card>
  );
}
