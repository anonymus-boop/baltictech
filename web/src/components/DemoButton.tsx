"use client";

import { useFormStatus } from "react-dom";

import { startDemo } from "@/app/login/actions";

function Submit() {
  const { pending } = useFormStatus();
  return (
    <button
      type="submit"
      disabled={pending}
      className="min-h-11 w-full rounded-control bg-signal px-4 text-sm font-medium text-signal-ink transition-opacity duration-150 ease-out hover:opacity-90 disabled:opacity-60"
    >
      {pending ? "Opening the demo…" : "Try the demo"}
    </button>
  );
}

export function DemoButton() {
  return (
    <form action={startDemo} className="rounded-panel border border-line bg-surface p-5">
      <p className="mb-3 text-sm text-muted">
        Just looking? Explore with real data. Read-only, no sign-up.
      </p>
      <Submit />
    </form>
  );
}
