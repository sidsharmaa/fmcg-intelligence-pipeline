import axios from "axios";

/**
 * Retry policy (05.md §52, 06.md §39): retry only transient failures — network
 * interruption, temporary backend unavailability, gateway timeout. Validation
 * failures (4xx) must never retry. Maximum 3 retries, exponential backoff.
 */
export function isTransientError(error: unknown): boolean {
  if (!axios.isAxiosError(error)) return true;
  if (!error.response) return true; // network error / timeout — no response received
  return error.response.status >= 500 || error.response.status === 408;
}

export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= 3) return false;
  return isTransientError(error);
}

export function retryDelay(attemptIndex: number): number {
  return Math.min(1000 * 2 ** attemptIndex, 30_000);
}
