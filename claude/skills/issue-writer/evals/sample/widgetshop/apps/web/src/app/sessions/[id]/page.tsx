import { listStepRuns } from '@widgetshop/core/session/step-run-store';

export default async function SessionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const stepRuns = await listStepRuns(id);
  return (
    <table>
      <thead>
        <tr>
          <th>Step</th>
          <th>Status</th>
          <th>Duration</th>
        </tr>
      </thead>
      <tbody>
        {stepRuns.map((run) => (
          <tr key={run.id}>
            <td>{run.kind}</td>
            <td>{run.status}</td>
            <td>{Math.round(run.durationMs / 1000)} s</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
