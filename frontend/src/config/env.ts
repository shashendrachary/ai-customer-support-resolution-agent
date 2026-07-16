import { z } from 'zod';

const EnvSchema = z.object({
  VITE_APP_NAME: z.string().default('Support Resolution Platform'),
  VITE_BACKEND_API_URL: z.string().url().default('http://localhost:8000'),
  VITE_API_TIMEOUT_MS: z.coerce.number().positive().default(10_000),
});

const parsedEnv = EnvSchema.parse(import.meta.env);

export const appConfig = {
  appName: parsedEnv.VITE_APP_NAME,
  apiBaseUrl: parsedEnv.VITE_BACKEND_API_URL,
  apiTimeoutMs: parsedEnv.VITE_API_TIMEOUT_MS,
} as const;
