import { db } from '../db';

export async function monthlyRevenue() {
  return db.many(
    "select date_trunc('month', date_created) as month, sum(total_cents) from orders group by 1",
  );
}
