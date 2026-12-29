import { Stepper, type StepItem } from '@/components/workflow/Stepper';

export type WorkflowStep = StepItem;

interface WorkflowStepperProps {
  steps: StepItem[];
  className?: string;
}

export function WorkflowStepper({ steps, className }: WorkflowStepperProps) {
  return <Stepper steps={steps} className={className} />;
}
