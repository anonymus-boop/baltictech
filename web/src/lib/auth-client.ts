import { createAuthClient } from "better-auth/react";

/** Browser-side auth calls (sign in, sign up, sign out) against /api/auth. */
export const authClient = createAuthClient();
