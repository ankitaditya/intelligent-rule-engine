/**
 * API Client with JWT Authentication
 * 
 * Wraps fetch API to automatically include JWT tokens and handle token refresh.
 */

import {
  getAccessToken,
  getRefreshToken,
  isAccessTokenExpired,
  refreshAccessToken,
  updateAccessToken,
  clearTokens,
} from './authClient';

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001';

export interface RequestOptions extends RequestInit {
  skipAuth?: boolean; // Skip JWT for public endpoints
}

/**
 * Fetch wrapper with automatic JWT injection and refresh handling
 */
export async function apiFetch(
  endpoint: string,
  options: RequestOptions = {}
): Promise<Response> {
  const { skipAuth = false, ...fetchOptions } = options;

  // Prepare URL
  const url = endpoint.startsWith('http')
    ? endpoint
    : `${API_BASE_URL}${endpoint}`;

  // Add JWT token to Authorization header if not skipped
  const headers = {
    ...fetchOptions.headers,
  } as Record<string, string>;

  if (!skipAuth) {
    // Check if token needs refresh
    if (isAccessTokenExpired()) {
      const refreshToken = getRefreshToken();
      if (refreshToken) {
        try {
          const response = await refreshAccessToken(refreshToken);
          updateAccessToken(response);
        } catch (error) {
          console.error('Token refresh failed, clearing tokens');
          clearTokens();
          // Re-throw to let caller handle re-login
          throw new Error('Session expired. Please log in again.');
        }
      }
    }

    const accessToken = getAccessToken();
    if (accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`;
    }
  }

  // Add content-type if not present (skip for FormData — browser sets boundary automatically)
  if (!headers['Content-Type'] && fetchOptions.body && !(typeof FormData !== 'undefined' && fetchOptions.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  try {
    let response = await fetch(url, {
      ...fetchOptions,
      headers,
    });

    // Handle 401 Unauthorized - token might be invalid
    if (response.status === 401 && !skipAuth) {
      console.warn('Received 401, attempting token refresh');
      const refreshToken = getRefreshToken();
      
      if (refreshToken) {
        try {
          const newTokenResponse = await refreshAccessToken(refreshToken);
          updateAccessToken(newTokenResponse);

          // Retry request with new token
          const newHeaders = {
            ...headers,
            'Authorization': `Bearer ${newTokenResponse.access_token}`,
          };

          response = await fetch(url, {
            ...fetchOptions,
            headers: newHeaders,
          });
        } catch (error) {
          console.error('Token refresh failed after 401');
          clearTokens();
          // Return original 401 response
          return response;
        }
      }
    }

    return response;
  } catch (error) {
    console.error('API request failed:', error);
    throw error;
  }
}

/**
 * Convenience method for GET requests
 */
export async function apiGet<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const response = await apiFetch(endpoint, {
    ...options,
    method: 'GET',
  });

  if (!response.ok) {
    throw new Error(`GET ${endpoint} failed: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Convenience method for POST requests
 */
export async function apiPost<T>(
  endpoint: string,
  body?: any,
  options: RequestOptions = {}
): Promise<T> {
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData
  const response = await apiFetch(endpoint, {
    ...options,
    method: 'POST',
    body: isFormData ? body : (body ? JSON.stringify(body) : undefined),
  });

  if (!response.ok) {
    throw new Error(`POST ${endpoint} failed: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Convenience method for PUT requests
 */
export async function apiPut<T>(
  endpoint: string,
  body?: any,
  options: RequestOptions = {}
): Promise<T> {
  const response = await apiFetch(endpoint, {
    ...options,
    method: 'PUT',
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    throw new Error(`PUT ${endpoint} failed: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Convenience method for DELETE requests
 */
export async function apiDelete<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const response = await apiFetch(endpoint, {
    ...options,
    method: 'DELETE',
  });

  if (!response.ok) {
    throw new Error(`DELETE ${endpoint} failed: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Public endpoint wrapper (no JWT required)
 */
export async function publicApiFetch(
  endpoint: string,
  options: RequestOptions = {}
): Promise<Response> {
  return apiFetch(endpoint, {
    ...options,
    skipAuth: true,
  });
}

/**
 * Public GET request
 */
export async function publicApiGet<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  return apiGet<T>(endpoint, {
    ...options,
    skipAuth: true,
  });
}
