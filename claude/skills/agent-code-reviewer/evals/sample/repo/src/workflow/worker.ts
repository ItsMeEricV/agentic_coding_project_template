import { claimJob, finishJob } from '../store/jobs';
import { handle } from './handle';

export async function runNext(workerId: string): Promise<boolean> {
  const job = await claimJob(workerId);
  if (!job) return false;
  try {
    await handle(job);
    await finishJob(job.id, workerId, null);
  } catch (error) {
    await finishJob(job.id, workerId, String(error));
  }
  return true;
}
