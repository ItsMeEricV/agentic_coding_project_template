import { listPlan } from '@/lib/plan/plan-store';
import { currentMember } from '@/lib/member';
import { PlanRow } from './plan-row';

export default async function MyPlanPage() {
  const member = await currentMember();
  const entries = await listPlan(member.id);
  return (
    <ul>
      {entries.map((entry) => (
        <PlanRow key={entry.id} entry={entry} timeZone={member.timeZone} />
      ))}
    </ul>
  );
}
