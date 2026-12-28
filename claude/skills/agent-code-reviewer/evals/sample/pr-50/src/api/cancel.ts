import { cancelJob } from '../store/charges';

export async function cancel(_request: Request, jobId: string): Promise<Response> {
  const cancelled = await cancelJob(jobId);
  return cancelled
    ? new Response(null, { status: 204 })
    : Response.json({ error: 'already_billed' }, { status: 409 });
}
