import { ExecutionStep } from "../components/ExecutionStepper";
import { PipelineProgressEvent } from "../services/api";

// Define step order for sequential progression
export const STEP_ORDER: Array<'router' | 'guardrails' | 'supervisor' | 'metadata' | 'sql' | 'execution' | 'results'> = [
  'router', 'guardrails', 'supervisor', 'metadata', 'sql', 'execution', 'results'
];

// Map backend status to frontend status
export function mapBackendStatus(backendStatus: string): 'pending' | 'running' | 'completed' | 'error' | 'skipped' {
  switch (backendStatus) {
    case 'in_progress':
      return 'running';
    case 'pending':
    case 'completed':
    case 'error':
    case 'skipped':
      return backendStatus as 'pending' | 'completed' | 'error' | 'skipped';
    default:
      return 'pending';
  }
}

// Get the current processing stage name for display
export function getCurrentStageName(stage: string): string {
  const stageNames: Record<string, string> = {
    'router': 'Router',
    'guardrails': 'Guardrails',
    'supervisor': 'Supervisor',
    'metadata': 'Metadata',
    'sql': 'SQL',
    'execution': 'Execution',
    'results': 'Results'
  };
  return stageNames[stage] || stage;
}

// Update steps sequentially - ensures forward-only progression
export function updateStepsSequentially(
  prevSteps: ExecutionStep[],
  progress: PipelineProgressEvent
): ExecutionStep[] {
  const currentStepIndex = STEP_ORDER.indexOf(progress.stage);
  const frontendStatus = mapBackendStatus(progress.status);
  
  return prevSteps.map((step) => {
    const stepIndex = STEP_ORDER.indexOf(step.id as any);
    
    // Update the current step being reported
    if (step.id === progress.stage) {
      return { ...step, status: frontendStatus };
    }
    
    // If current step is being updated to "running" or "completed", ensure previous steps are completed
    // Skip this logic for "skipped" status - let backend control skipped steps explicitly
    if ((frontendStatus === 'running' || frontendStatus === 'completed') && stepIndex < currentStepIndex) {
      // Mark all previous steps as completed if they're not already completed, error, or skipped
      if (step.status !== 'completed' && step.status !== 'error' && step.status !== 'skipped') {
        return { ...step, status: 'completed' as const };
      }
    }
    
    // Keep other steps unchanged - let backend control progression
    return step;
  });
}

// Get the current active stage (the one that's running or the last completed one)
export function getCurrentActiveStage(steps: ExecutionStep[]): string | null {
  // Find the first running step
  const runningStep = steps.find(step => step.status === 'running');
  if (runningStep) {
    return runningStep.id;
  }
  
  // If no running step, find the last completed step
  const completedSteps = steps.filter(step => step.status === 'completed');
  if (completedSteps.length > 0) {
    const lastCompletedIndex = Math.max(
      ...completedSteps.map(step => STEP_ORDER.indexOf(step.id as any))
    );
    const nextStepIndex = lastCompletedIndex + 1;
    if (nextStepIndex < STEP_ORDER.length) {
      return STEP_ORDER[nextStepIndex];
    }
  }
  
  return null;
}

