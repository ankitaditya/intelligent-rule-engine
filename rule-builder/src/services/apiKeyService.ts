/**
 * API Key Service
 * Handles all API key management operations via backend endpoints
 */

import { apiClient } from './apiClient'

export interface ApiKey {
  id: string
  name: string
  key_prefix: string
  created_at: string
  expires_at?: string | null
  last_used: string | null
  is_active: boolean
}

export interface ApiKeyCreateRequest {
  name: string
  expires_in_days?: number | null
}

export interface ApiKeyCreateResponse {
  id: string
  name: string
  key: string // Plain key - only shown once
  created_at: string
}

export class ApiKeyService {
  private static readonly BASE_URL = '/api/v1/auth/api-keys'

  /**
   * Create a new API key
   * @param name - Friendly name for the API key
   * @param expiresInDays - Optional number of days until the key expires (null = never expires)
   * @returns The created key (plain key shown once)
   */
  static async createApiKey(name: string, expiresInDays?: number | null): Promise<ApiKeyCreateResponse> {
    const response = await apiClient.post<ApiKeyCreateResponse>(this.BASE_URL, {
      name,
      expires_in_days: expiresInDays
    })
    return response.data
  }

  /**
   * List all API keys for the current user
   * @returns List of API keys (without the plain key value)
   */
  static async listApiKeys(): Promise<ApiKey[]> {
    const response = await apiClient.get<{ api_keys: ApiKey[] }>(this.BASE_URL)
    return response.data.api_keys || []
  }

  /**
   * Delete an API key
   * @param keyId - The key ID to delete
   */
  static async deleteApiKey(keyId: string): Promise<void> {
    await apiClient.delete(`${this.BASE_URL}/${keyId}`)
  }
}
