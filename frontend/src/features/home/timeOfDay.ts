/**
 * Time-of-day greeting helper. Pure and dependency-free so it's easy to test
 * and reuse. Defaults to the current time but accepts an injected date.
 */

export function getGreeting(date: Date = new Date()): string {
  const hour = date.getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}
