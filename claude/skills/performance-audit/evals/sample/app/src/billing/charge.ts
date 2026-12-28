import * as Sentry from '@sentry/node';
import { cardProvider } from './provider';

export async function chargeCard(accountId: string, cents: number) {
  if (cents <= 0) return { status: 'skipped' as const };
  Sentry.setTag('billing.account', accountId);
  return cardProvider.charge({ accountId, cents });
}
