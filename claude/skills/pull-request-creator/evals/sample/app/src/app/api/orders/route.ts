import { NextResponse } from 'next/server';
import { cartTotalCents } from '@/lib/cart';
import { prisma } from '@/lib/prisma';
import { stripe } from '@/lib/stripe';

export async function POST(request: Request) {
  const { cartId } = await request.json();
  const totalCents = await cartTotalCents(cartId);
  const order = await prisma.order.create({ data: { totalCents } });
  const intent = await stripe.paymentIntents.create({
    amount: totalCents,
    currency: 'usd',
    metadata: { orderId: order.id },
  });
  await prisma.order.update({ where: { id: order.id }, data: { paymentIntentId: intent.id } });
  return NextResponse.json({ orderId: order.id, clientSecret: intent.client_secret });
}
