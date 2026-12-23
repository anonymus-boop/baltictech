import { toNextJsHandler } from "better-auth/next-js";

import { auth } from "@/lib/auth";

// Better Auth's endpoints: sign-in, sign-up, sign-out, session, /token and /jwks.
export const { GET, POST } = toNextJsHandler(auth);
