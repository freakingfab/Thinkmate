/**
 * Tiny className joiner. Filters out falsy values so conditional classes read
 * cleanly, e.g. `cn("base", isActive && "active")`. Kept dependency-free.
 */
export function cn(
  ...parts: Array<string | false | null | undefined>
): string {
  return parts.filter(Boolean).join(" ");
}
