import { type ReactNode, Suspense } from "react";
import { headers } from "next/headers";
import { redirect } from "next/navigation";

import { Nav } from "@/components/Nav";
import { SignOutButton } from "@/components/SignOutButton";
import { auth } from "@/lib/auth";

// The shell is static and prerendered; only the user bar and page data stream in per request.
// Data itself is protected where it's read: getApi() redirects without a session, and the
// API rejects requests without a valid token.
export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh md:grid md:grid-cols-[220px_1fr]">
      <aside className="border-b border-line px-4 py-3 md:sticky md:top-0 md:h-dvh md:border-r md:border-b-0 md:py-5">
        <div className="flex items-center justify-between gap-4 md:block">
          <p className="font-mono text-xs tracking-[0.2em] text-signal uppercase md:mb-6 md:px-3">
            BalticTech
          </p>
          <Nav />
        </div>
      </aside>

      <div className="min-w-0">
        <div className="flex min-h-[61px] items-center justify-end gap-3 border-b border-line px-4 py-2 md:px-8">
          <Suspense fallback={<div className="h-5 w-48 animate-pulse rounded-control bg-surface" />}>
            <UserBar />
          </Suspense>
        </div>
        <main className="mx-auto max-w-6xl px-4 py-6 md:px-8 md:py-8">{children}</main>
      </div>
    </div>
  );
}

async function UserBar() {
  const session = await auth.api.getSession({ headers: await headers() });
  if (!session) redirect("/login");

  return (
    <>
      <p className="truncate text-sm text-muted">
        {session.user.email}
        <span className="ml-2 rounded-sm border border-line-strong px-1.5 py-0.5 text-[11px]">
          {session.user.role}
        </span>
      </p>
      <SignOutButton />
    </>
  );
}
