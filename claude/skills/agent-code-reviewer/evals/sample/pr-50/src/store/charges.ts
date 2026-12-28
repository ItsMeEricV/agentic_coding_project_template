import { v7 as uuidv7 } from 'uuid';
import { sql } from './sql';

/** Refuses a job that has a charge, so a charge and a cancel never both win. */
export async function cancelJob(jobId: string): Promise<boolean> {
  return sql.begin(async (tx) => {
    await tx`select id from jobs where id = ${jobId} for update`;
    const rows = await tx`
      update jobs set cancelled_at = now()
      where id = ${jobId} and not exists (select 1 from charges where job_id = ${jobId})
      returning id`;
    return rows.length === 1;
  });
}

/** One charge per job: a repeat, or a cancelled job, inserts nothing. */
export async function chargeJob(jobId: string, cents: number): Promise<void> {
  await sql.begin(async (tx) => {
    await tx`select id from jobs where id = ${jobId} for update`;
    await tx`
      insert into charges (id, job_id, cents)
      select ${uuidv7()}, id, ${cents} from jobs where id = ${jobId} and cancelled_at is null
      on conflict (job_id) do nothing`;
  });
}
