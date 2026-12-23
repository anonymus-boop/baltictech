"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { authClient } from "@/lib/auth-client";

type Mode = "signin" | "signup";

const inputClass =
  "mt-1 block min-h-11 w-full rounded-control border border-line-strong bg-bg px-3 text-sm text-ink placeholder:text-muted";

export function LoginForm() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("signin");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setPending(true);
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email"));
    const password = String(form.get("password"));

    const { error } =
      mode === "signin"
        ? await authClient.signIn.email({ email, password })
        : await authClient.signUp.email({ name: String(form.get("name")), email, password });

    setPending(false);
    if (error) {
      setError(error.message ?? "Something went wrong. Please try again.");
      return;
    }
    router.push("/");
    router.refresh();
  }

  const signingIn = mode === "signin";
  return (
    <form onSubmit={onSubmit} className="space-y-4" noValidate={false}>
      {!signingIn && (
        <label className="block text-sm">
          Name
          <input name="name" required autoComplete="name" className={inputClass} />
        </label>
      )}
      <label className="block text-sm">
        Email
        <input
          name="email"
          type="email"
          required
          autoComplete="email"
          className={inputClass}
        />
      </label>
      <label className="block text-sm">
        Password
        <input
          name="password"
          type="password"
          required
          minLength={10}
          autoComplete={signingIn ? "current-password" : "new-password"}
          aria-describedby={signingIn ? undefined : "password-hint"}
          className={inputClass}
        />
      </label>
      {!signingIn && (
        <p id="password-hint" className="-mt-2 text-xs text-muted">
          At least 10 characters.
        </p>
      )}

      {error && (
        <p role="alert" className="rounded-control border border-down/40 px-3 py-2 text-sm text-down">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={pending}
        className="min-h-11 w-full rounded-control bg-signal px-4 text-sm font-medium text-signal-ink transition-opacity duration-150 ease-out hover:opacity-90 disabled:opacity-60"
      >
        {pending ? (signingIn ? "Signing in…" : "Creating account…") : signingIn ? "Sign in" : "Create account"}
      </button>

      <p className="text-center text-sm text-muted">
        {signingIn ? "No account yet?" : "Already have an account?"}{" "}
        <button
          type="button"
          onClick={() => {
            setMode(signingIn ? "signup" : "signin");
            setError(null);
          }}
          className="text-link hover:underline"
        >
          {signingIn ? "Create one" : "Sign in"}
        </button>
      </p>
    </form>
  );
}
