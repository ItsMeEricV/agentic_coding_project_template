export async function withRetry<T>(
  run: () => Promise<T>,
  { attempts, onRetry }: { attempts: number; onRetry: (attempt: number) => void },
): Promise<T> {
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await run();
    } catch (error) {
      if (attempt >= attempts) throw error;
      onRetry(attempt);
    }
  }
}
