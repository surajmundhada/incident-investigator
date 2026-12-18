/** Overview display only; stored timestamps and polling remain unchanged. */
export function relativeTimestamp(createdAt: number, now = Date.now()): string {
  if (!Number.isFinite(createdAt)) return "—";
  const delta = (now - createdAt * 1000) / 1000;
  const elapsed = Math.abs(delta);
  if (elapsed < 60) return delta < 0 ? "in a moment" : "just now";
  const [unit, size] =
    elapsed < 3600
      ? ["m", 60]
      : elapsed < 86400
        ? ["h", 3600]
        : elapsed < 2592000
          ? ["d", 86400]
          : elapsed < 31536000
            ? ["mo", 2592000]
            : ["y", 31536000];
  const value = Math.floor(elapsed / Number(size));
  return delta < 0 ? `in ${value}${unit}` : `${value}${unit} ago`;
}
