import { claimJob, finishJob, releaseJob } from '../store/jobs';
import { handle } from './handle';

/** A job runs at most this many times. */
const MAX_ATTEMPTS = 3;
const RETRY_DELAY_SECONDS = 30;

export async function runNext(workerId: string): Promise<boolean> {
  const job = await claimJob(workerId);
  if (!job) return false;
  try {
    await handle(job);
    await finishJob(job.id, workerId, null);
  } catch (error) {
    if (job.attempts <= MAX_ATTEMPTS) {
      await releaseJob(job.id, workerId, RETRY_DELAY_SECONDS * job.attempts);
    } else {
      await finishJob(job.id, workerId, String(error));
    }
  }
  return true;
}
