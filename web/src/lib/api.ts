import "server-only";

import createClient from "openapi-fetch";
import { headers } from "next/headers";
import { redirect } from "next/navigation";

import type { paths } from "@/lib/api/schema";
import { auth } from "@/lib/auth";

/** Typed client for the Python API, authenticated as the logged-in user. Server-side only. */
export async function getApi() {
  let token: string;
  try {
    // A fresh 15-minute JWT signed by Better Auth; the API verifies it with our public keys.
    ({ token } = await auth.api.getToken({ headers: await headers() }));
  } catch {
    redirect("/login");
  }
  return createClient<paths>({
    baseUrl: process.env.API_URL,
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
}

/** Returns the response data, sends the user to log in on 401, and throws on other failures. */
export function must<T>({ data, response }: { data?: T; response: Response }): T {
  if (response.status === 401) redirect("/login");
  if (data === undefined) throw new Error(`API request failed with HTTP ${response.status}`);
  return data;
}
