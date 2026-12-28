import { db } from '../db';
import { chargeCard } from '../billing/charge';

type Line = { sku: string; quantity: number };

export async function checkout(accountId: string, lines: Line[], code: string) {
  const coupon = await db.one('select * from coupons where lower(code) = lower($1)', [code]);

  let total = 0;
  for (const line of lines) {
    const price = await db.one('select cents from prices where sku = $1', [line.sku]);
    total += price.cents * line.quantity;
  }

  total = Math.round(total * (1 - (coupon?.percent_off ?? 0) / 100));
  await chargeCard(accountId, total);
  await db.run(
    'insert into orders (id, account_id, total_cents, date_created) values ($1, $2, $3, now())',
    [db.newId(), accountId, total],
  );
  return { total };
}
