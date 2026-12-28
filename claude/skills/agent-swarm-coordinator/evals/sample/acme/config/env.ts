/** Every environment variable the app reads. A new one needs the user's yes. */
export const ENV = ['DATABASE_URL', 'SESSION_SECRET', 'STRIPE_SECRET_KEY'] as const;
