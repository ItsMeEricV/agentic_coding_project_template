import { NextResponse } from 'next/server';
import { logger } from '@/lib/logger';
import { prisma } from '@/lib/prisma';

const PENDING_LIMIT_MS = 24 * 60 * 60 * 1000;

export async function GET() {
  const { count } = await prisma.order.updateMany({
    where: { status: 'pending', dateCreated: { lt: new Date(Date.now() - PENDING_LIMIT_MS) } },
    data: { status: 'expired' },
  });
  logger.info('orders.expired', { count });
  return NextResponse.json({ expired: count });
}
