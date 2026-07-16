import axios, { AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios';

import { appConfig } from '@config/env';

export type ApiError = {
  message: string;
  status?: number;
  code?: string;
};

export const apiClient = axios.create({
  baseURL: appConfig.apiBaseUrl,
  timeout: appConfig.apiTimeoutMs,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  config.headers.set('X-Client', 'support-resolution-frontend');
  return config;
});

apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError<{ error?: { message?: string; code?: string } }>) => {
    const apiError: ApiError = {
      message:
        error.response?.data?.error?.message ??
        error.message ??
        'An unexpected API client error occurred.',
      status: error.response?.status,
      code: error.response?.data?.error?.code ?? error.code,
    };

    return Promise.reject(apiError);
  },
);
