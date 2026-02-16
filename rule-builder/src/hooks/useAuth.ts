/**
 * useAuth Hook
 * 
 * Provides authentication context and functions for token management.
 */

import { useEffect, useState, useCallback } from 'react';
import { useMsal } from '@azure/msal-react';
import {
  exchangeEntraIdTokenForJWT,
  storeTokens,
  clearTokens,
  getAccessToken,
  hasValidTokens,
} from '../api/authClient';
import { isJWTExpired } from '../utils/jwtUtils';

interface UseAuthReturn {
  isLoading: boolean;
  error: string | null;
  accessToken: string | null;
  hasValidTokens: boolean;
  exchangeToken: () => Promise<void>;
  logout: () => void;
}

export function useAuth(): UseAuthReturn {
  const { instance, accounts } = useMsal();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);

  const exchangeToken = useCallback(async () => {
    if (!accounts || accounts.length === 0) {
      setError('No account found');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      // Get the Entra ID token
      const tokenResponse = await instance.acquireTokenSilent({
        scopes: ['User.Read'],
        account: accounts[0],
      });

      // Exchange for JWT
      const jwtTokens = await exchangeEntraIdTokenForJWT(tokenResponse.accessToken);
      
      // Store JWT tokens
      storeTokens(jwtTokens);
      
      setAccessToken(jwtTokens.access_token);
      console.log('Successfully exchanged Entra ID token for JWT');
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Token exchange failed';
      setError(errorMessage);
      console.error('Token exchange error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [instance, accounts]);

  const logout = useCallback(() => {
    clearTokens();
    setAccessToken(null);
    console.log('Tokens cleared from localStorage');
    instance.logoutRedirect().catch(err => {
      const errorMessage = err instanceof Error ? err.message : 'Logout failed';
      setError(errorMessage);
      console.error('Logout error:', err);
    });
  }, [instance]);

  // Check for existing token on mount
  useEffect(() => {
    const token = getAccessToken();
    if (token && !isJWTExpired(token)) {
      setAccessToken(token);
    } else {
      // Token expired or missing - clear it
      clearTokens();
    }
  }, []);

  return {
    isLoading,
    error,
    accessToken,
    hasValidTokens: hasValidTokens(),
    exchangeToken,
    logout,
  };
}
