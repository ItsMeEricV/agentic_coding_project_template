import { db } from '../db';

/** One row per model call. Nothing reads these rows per step run yet. */
export async function recordModelCall(stepRunId: string, model: string, costUsd: number) {
  await db.query('insert into model_calls (step_run_id, model, cost_usd) values ($1, $2, $3)', [
    stepRunId,
    model,
    costUsd,
  ]);
}

export async function sessionCostUsd(sessionId: string): Promise<number> {
  const [row] = await db.query(
    'select coalesce(sum(c.cost_usd), 0) as total from model_calls c join step_runs r on r.id = c.step_run_id where r.session_id = $1',
    [sessionId],
  );
  return Number(row.total);
}
