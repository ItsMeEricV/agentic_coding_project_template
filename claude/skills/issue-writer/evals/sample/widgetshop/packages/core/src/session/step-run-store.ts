import { db } from '../db';

export type StepRun = {
  id: string;
  kind: 'plan' | 'write' | 'review';
  status: 'running' | 'done' | 'failed';
  durationMs: number;
};

export async function listStepRuns(sessionId: string): Promise<StepRun[]> {
  return db.query(
    'select id, kind, status, duration_ms as "durationMs" from step_runs where session_id = $1 order by started_at limit 200',
    [sessionId],
  );
}
