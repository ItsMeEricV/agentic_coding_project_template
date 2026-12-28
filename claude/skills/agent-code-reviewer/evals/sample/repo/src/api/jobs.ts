import { insertJob } from '../store/jobs';

export async function enqueue(request: Request): Promise<Response> {
  const { region, size, payload } = await request.json();
  const id = await insertJob(region, size, payload);
  return Response.json({ id }, { status: 202 });
}
