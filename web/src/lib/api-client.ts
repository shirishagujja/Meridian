import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";

import { useAuthStore } from "@/lib/auth-store";
import type { AccessTokenResponse } from "@/lib/types";
import { resolveApiUrl } from "@/lib/resolve-api-url";

const API_URL = resolveApiUrl();

export const apiClient = axios.create({
  baseURL: API_URL,
  withCredentials: true, // send/receive the httpOnly refresh cookie
});

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshInFlight: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  try {
    const response = await axios.post<AccessTokenResponse>(
      `${API_URL}/api/v1/auth/refresh`,
      {},
      { withCredentials: true },
    );
    useAuthStore.getState().setAuth(response.data.access_token, response.data.user);
    return response.data.access_token;
  } catch {
    useAuthStore.getState().clearAuth();
    return null;
  }
}

interface RetriableConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetriableConfig | undefined;
    const isAuthEndpoint = config?.url?.includes("/api/v1/auth/");

    if (error.response?.status === 401 && config && !config._retried && !isAuthEndpoint) {
      config._retried = true;
      refreshInFlight ??= refreshAccessToken().finally(() => {
        refreshInFlight = null;
      });
      const newToken = await refreshInFlight;
      if (newToken) {
        config.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(config);
      }
    }

    return Promise.reject(error);
  },
);

export async function bootstrapSession(): Promise<void> {
  // setAuth/clearAuth inside refreshAccessToken both flip isBootstrapping off.
  await refreshAccessToken();
}
