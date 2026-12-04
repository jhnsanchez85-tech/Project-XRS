import { createClient } from "@supabase/supabase-js";
const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
export const auth =
  url && key
    ? createClient(url, key, {
        auth: {
          flowType: "pkce",
          detectSessionInUrl: true,
          persistSession: true,
        },
      })
    : null;
export const apiBase =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = (await auth?.auth.getSession())?.data.session?.access_token;
  const response = await fetch(
    apiBase + (path.startsWith("/v1/") ? path : "/v1" + path),
    {
      ...init,
      cache: "no-store",
      headers: {
        ...(init.body && !(init.body instanceof FormData)
          ? { "Content-Type": "application/json" }
          : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init.headers,
      },
    },
  );
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail =
      typeof body.detail === "string"
        ? body.detail
        : Array.isArray(body.detail)
          ? body.detail
              .map((error: { loc?: (string | number)[]; msg?: string }) => {
                const loc = error.loc?.filter((x) => x !== "body") || [];
                return `${loc[0] === "rows" ? `Row ${loc[1]}${loc.length > 2 ? `, column ${loc.slice(2).join(".")}` : ""}` : loc.join(".") || "Input"}: ${error.msg || "Invalid value"}`;
              })
              .join("; ")
          : `Request failed (${response.status})`;
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}
export type Project = {
  id: string;
  name: string;
  description: string;
  created_at: string;
  status: "active" | "archived";
  project_type: string;
  phase: string;
  objectives: string;
  responsible: string;
  start_date: string | null;
  end_date: string | null;
  operational_constraints: Record<string, string>;
};
export type Scenario = {
  id: string;
  name: string;
  context: Record<string, string>;
  risks: { name: string; probability: number; impact: number }[];
  constraints: Record<string, string>;
  version?: number;
  version_id?: string;
};
export type Recommendation = {
  id: string;
  title: string;
  score?: number;
  decomposition?: Record<string, number>;
  explanation?: string;
  evidence?: { kind: string; text: string; source_uri?: string }[];
  contrastive?: string;
  counterfactual?: string;
};
export type Trial = {
  id: string;
  period: number;
  condition: "A" | "B" | "C";
  identity: string;
  recommendations: Recommendation[];
  instruction: string;
  paused: boolean;
};

export async function download(path: string, filename: string): Promise<void> {
  const token = (await auth?.auth.getSession())?.data.session?.access_token;
  const response = await fetch(apiBase + "/v1" + path, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    cache: "no-store",
  });
  if (!response.ok)
    throw new Error(
      `Download failed (${response.status}). Check your access and try again.`,
    );
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
