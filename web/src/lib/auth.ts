import { betterAuth } from "better-auth";
import { nextCookies } from "better-auth/next-js";
import { jwt } from "better-auth/plugins";
import { Pool } from "pg";

export const ROLES = ["viewer", "analyst", "admin"] as const;
export type Role = (typeof ROLES)[number];

export const auth = betterAuth({
  database: new Pool({ connectionString: process.env.DATABASE_URL }),
  emailAndPassword: { enabled: true, minPasswordLength: 10 },
  user: {
    additionalFields: {
      // input: false means a user can never set their own role at sign-up.
      role: { type: "string", required: false, defaultValue: "viewer", input: false },
    },
  },
  plugins: [
    // Signs a 15-minute JWT for calls to the Python API, which checks it with our public keys.
    jwt({
      jwt: {
        expirationTime: "15m",
        definePayload: ({ user }) => ({ email: user.email, role: user.role }),
      },
    }),
    nextCookies(), // lets server actions set the session cookie; must be the last plugin
  ],
});
