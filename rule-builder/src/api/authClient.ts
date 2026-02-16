/**
 * Authentication Client
 * 
 * Handles JWT token exchange and refresh logic after Entra ID login.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001';

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  refresh_expires_in: number;
}

export interface TokenRefreshResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

/**
 * Exchange Entra ID token for JWT tokens
 */
export async function exchangeEntraIdTokenForJWT(entraIdToken: string): Promise<TokenResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/auth/token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        entra_id_token: entraIdToken,
      }),
    });

    if (!response.ok) {
      throw new Error(`Token exchange failed: ${response.statusText}`);
    }

    const data: TokenResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error exchanging Entra ID token for JWT:', error);
    throw error;
  }
}

/**
 * Refresh an expired access token using refresh token
 */
export async function refreshAccessToken(refreshToken: string): Promise<TokenRefreshResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        refresh_token: refreshToken,
      }),
    });

    if (!response.ok) {
      throw new Error(`Token refresh failed: ${response.statusText}`);
    }

    const data: TokenRefreshResponse = await response.json();
    return data;
  } catch (error) {
    console.error('Error refreshing access token:', error);
    throw error;
  }
}

/**
 * Store JWT tokens in localStorage
 */
export function storeTokens(response: TokenResponse): void {
  const now = Date.now();
  localStorage.setItem('jwt_access_token', response.access_token);
  localStorage.setItem('jwt_refresh_token', response.refresh_token);
  localStorage.setItem('jwt_access_token_expires_at', String(now + response.expires_in * 1000));
  localStorage.setItem('jwt_refresh_token_expires_at', String(now + response.refresh_expires_in * 1000));
}

/**
 * Store new access token after refresh
 */
export function updateAccessToken(response: TokenRefreshResponse): void {
  const now = Date.now();
  localStorage.setItem('jwt_access_token', response.access_token);
  localStorage.setItem('jwt_access_token_expires_at', String(now + response.expires_in * 1000));
}

/**
 * Get stored JWT access token
 */
export function getAccessToken(): string | null {
  return localStorage.getItem('jwt_access_token');
}

/**
 * Get stored JWT refresh token
 */
export function getRefreshToken(): string | null {
  return localStorage.getItem('jwt_refresh_token');
}

/**
 * Check if access token is expired
 */
export function isAccessTokenExpired(): boolean {
  const expiresAt = localStorage.getItem('jwt_access_token_expires_at');
  if (!expiresAt) return true;
  return Date.now() >= parseInt(expiresAt);
}

/**
 * Check if refresh token is expired
 */
export function isRefreshTokenExpired(): boolean {
  const expiresAt = localStorage.getItem('jwt_refresh_token_expires_at');
  if (!expiresAt) return true;
  return Date.now() >= parseInt(expiresAt);
}

/**
 * Clear stored tokens
 */
export function clearTokens(): void {
  localStorage.removeItem('jwt_access_token');
  localStorage.removeItem('jwt_refresh_token');
  localStorage.removeItem('jwt_access_token_expires_at');
  localStorage.removeItem('jwt_refresh_token_expires_at');
}

/**
 * Check if user has valid JWT tokens
 */
export function hasValidTokens(): boolean {
  const accessToken = getAccessToken();
  return !!accessToken && !isAccessTokenExpired();
}
