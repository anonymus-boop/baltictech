import type { Metadata } from "next";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { DemoButton } from "@/components/DemoButton";
import { LoginForm } from "@/components/LoginForm";
import { auth } from "@/lib/auth";

export const metadata: Metadata = { title: "Sign in" };

// The form is static; only the "already signed in?" check runs per request.
export default function LoginPage() {
  return (
    <main className="flex min-h-dvh items-center justify-center px-4 py-12">
      <Suspense fallback={null}>
        <RedirectIfSignedIn />
      </Suspense>
      <div className="w-full max-w-sm">
        <p className="font-mono text-xs tracking-[0.2em] text-signal uppercase">BalticTech</p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">Sign in</h1>
        <p className="mt-1 text-sm text-muted">
          US software momentum, researched for the Baltic market.
        </p>
        {process.env.DEMO_ENABLED === "true" && (
          <div className="mt-6">
            <DemoButton />
            <p className="mt-6 text-center text-xs text-muted">or sign in with your account</p>
          </div>
        )}
        <div className="mt-6 rounded-panel border border-line bg-surface p-5">
          <LoginForm />
        </div>
      </div>
    </main>
  );
}

async function RedirectIfSignedIn() {
  if (await auth.api.getSession({ headers: await headers() })) redirect("/");
  return null;
}
