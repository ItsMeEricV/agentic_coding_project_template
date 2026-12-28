import { formatSessionDate, formatSessionTime, type Session } from '@/lib/plan/session';

export function PlanRow({ entry, timeZone }: { entry: Session; timeZone: string }) {
  return (
    <li>
      <strong>{entry.title}</strong>
      <span>{formatSessionDate(entry.startsAt, timeZone)}</span>
      <span>{formatSessionTime(entry.startsAt, 'UTC')}</span>
      <button className="bg-green-600" disabled>
        Planned
      </button>
    </li>
  );
}
