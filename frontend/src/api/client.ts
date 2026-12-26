import type { Store } from "./types";
declare global {
  interface Window {
    seed: string;
  }
}
export const offline = !!window.seed;
let key = "";
export async function request<T>(
  path: string,
  body?: unknown,
  token = key,
): Promise<T> {
  if (offline)
    throw Error(
      "This copy is read-only. Start the local server for writer tools.",
    );
  const resp = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: { "X-API-Key": token, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!resp.ok) throw Error((await resp.json()).detail || "Request failed");
  return resp.json();
}
export async function load(token?: string): Promise<Store> {
  if (offline) {
    const data = Uint8Array.from(atob(window.seed), (s) => s.charCodeAt(0));
    return new Response(
      new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip")),
    ).json();
  }
  const next =
    token ?? (key || (await request<{ reader: string }>("/session")).reader);
  const data = await request<Store>("/snapshot", undefined, next);
  key = next;
  return data;
}
