'use server';

import { db } from '@/lib/db';
import { currentMember } from '@/lib/member';
import type { Session } from './session';

export async function addToPlan(sessionId: string) {
  const member = await currentMember();
  await db.planEntry.create({ data: { memberId: member.id, sessionId } });
}

export async function listPlan(memberId: string): Promise<Session[]> {
  const entries = await db.planEntry.findMany({
    where: { memberId },
    include: { session: true },
    orderBy: { session: { startsAt: 'asc' } },
    take: 50,
  });
  return entries.map((entry) => entry.session);
}
