import { addToPlan } from '@/lib/plan/plan-store';
import { formatSessionTime, type Session } from '@/lib/plan/session';

export function SessionCard({ session, timeZone }: { session: Session; timeZone: string }) {
  return (
    <article>
      <h3>{session.title}</h3>
      <p>{formatSessionTime(session.startsAt, timeZone)}</p>
      <form action={addToPlan.bind(null, session.id)}>
        <button type="submit">Add to plan</button>
      </form>
    </article>
  );
}
