import { chargeJob } from '../store/charges';
import type { Job } from '../store/jobs';
import { PRICES } from '../store/prices';

/** Safe to run again after a crash: chargeJob keeps one charge per job. */
export async function billJob(job: Job, month: string): Promise<void> {
  const price = PRICES.find(
    (row) => row.region === job.region && row.size === job.size && row.month === month,
  );
  if (!price) throw new Error(`No price for ${job.region} ${job.size} in ${month}`);
  await chargeJob(job.id, price.cents);
}
