export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof body?.detail === "string"
        ? body.detail
        : Array.isArray(body?.detail)
          ? body.detail.map((x: { msg: string }) => x.msg).join("; ")
          : `Request failed (${response.status}). Check that the local API is running.`;
    const retry = response.headers.get("Retry-After");
    throw new Error(
      response.status === 429 && retry && /^\d+$/.test(retry)
        ? `${detail} Try again in ${retry} seconds.`
        : detail,
    );
  }
  return body as T;
}
export function date(value: string | number) {
  return new Date(
    typeof value === "number" ? value * 1000 : value,
  ).toLocaleString();
}
export function download(value: unknown, name: string) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
