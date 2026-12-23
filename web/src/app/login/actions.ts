"use server";

import { randomBytes } from "node:crypto";
import { headers } from "next/headers";
import { redirect } from "next/navigation";

import { auth } from "@/lib/auth";

/**
 * One-click demo for visitors (e.g. interviewers): signs them in as a fresh throwaway account.
 * Each visitor gets their own account, so nobody can change a shared demo password and lock
 * others out. New accounts are always "viewer" (see lib/auth.ts), so they can only read.
 */
export async function startDemo(): Promise<void> {
  if (process.env.DEMO_ENABLED !== "true") throw new Error("The demo is turned off.");

  const id = randomBytes(6).toString("hex");
  await auth.api.signUpEmail({
    body: {
      name: "Demo visitor",
      email: `demo-${id}@demo.baltictech.test`,
      password: randomBytes(24).toString("base64url"),
    },
    headers: await headers(),
  });
  redirect("/");
}
