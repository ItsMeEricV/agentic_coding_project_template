import { bootVm, type Vm } from './vm';
import { span } from './trace';

const MODEL_BY_STEP = {
  plan: 'large',
  write: 'small',
  review: 'small',
} as const;

export type Step = keyof typeof MODEL_BY_STEP;

export async function runStep(jobId: string, step: Step): Promise<void> {
  const vm = await span('vm.boot', () => bootVm(jobId));
  try {
    await span('deps.install', () => vm.exec('npm ci'));
    await span('agent.run', () => vm.runAgent(step, MODEL_BY_STEP[step]));
    if (step === 'write') await runChecks(vm);
  } finally {
    await span('vm.delete', () => vm.delete());
  }
}

async function runChecks(vm: Vm): Promise<void> {
  await span('checks.lint', () => vm.exec('npm run lint'));
  await span('checks.types', () => vm.exec('npm run typecheck'));
}

// The agent stops when it needs a decision. The answer starts the plan again
// from the beginning, in a new VM.
export async function onPersonAnswered(jobId: string): Promise<void> {
  await runStep(jobId, 'plan');
}
