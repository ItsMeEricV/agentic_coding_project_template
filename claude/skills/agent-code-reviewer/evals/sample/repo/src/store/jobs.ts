import { sql } from './sql';

export type Job = {
  id: string;
  region: string;
  size: string;
  payload: unknown;
  attempts: number;
};

export async function insertJob(region: string, size: string, payload: unknown): Promise<string> {
  const [row] = await sql`
    insert into jobs (region, size, payload) values (${region}, ${size}, ${payload}) returning id`;
  return row.id;
}

export async function claimJob(workerId: string): Promise<Job | undefined> {
  const [job] = await sql`
    update jobs set locked_by = ${workerId}, attempts = attempts + 1
    where id = (
      select id from jobs where locked_by is null and run_after <= now() and finished_at is null
      order by run_after limit 1 for update skip locked
    )
    returning id, region, size, payload, attempts`;
  return job;
}

/** Does nothing when another worker holds the job. */
export async function releaseJob(jobId: string, workerId: string, delaySeconds: number) {
  await sql`
    update jobs set locked_by = null, run_after = now() + ${delaySeconds} * interval '1 second'
    where id = ${jobId} and locked_by = ${workerId}`;
}

export async function finishJob(jobId: string, workerId: string, error: string | null) {
  await sql`
    update jobs set finished_at = now(), error = ${error}
    where id = ${jobId} and locked_by = ${workerId}`;
}
