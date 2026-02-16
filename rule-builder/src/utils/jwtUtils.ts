/**
 * JWT Token Utilities
 * Utilities for decoding and extracting claims from JWT tokens
 */

interface JWTPayload {
  email: string
  name?: string
  oid?: string
  is_admin?: boolean
  user_status?: string
  token_type: string
  exp: number
}

/**
 * Decode JWT payload (without verification)
 * Note: This is safe because we're only reading the payload, not trusting it for security
 * The server always validates the JWT signature
 *
 * @param token - JWT token string
 * @returns Decoded payload or null if invalid
 */
export function decodeJWT(token: string): JWTPayload | null {
  try {
    const parts = token.split('.')
    if (parts.length !== 3) {
      console.warn('Invalid JWT format')
      return null
    }

    const payload = parts[1]
    const decoded = JSON.parse(atob(payload))
    return decoded
  } catch (error) {
    console.error('Failed to decode JWT:', error)
    return null
  }
}

/**
 * Get current user from stored JWT token
 * @returns Decoded JWT payload or null
 */
export function getCurrentUserFromJWT(): JWTPayload | null {
  try {
    const token = localStorage.getItem('jwt_access_token')
    if (!token) {
      return null
    }
    return decodeJWT(token)
  } catch (error) {
    console.error('Failed to get current user:', error)
    return null
  }
}

/**
 * Check if current user is admin
 * @returns true if user is admin, false otherwise
 */
export function isCurrentUserAdmin(): boolean {
  const user = getCurrentUserFromJWT()
  return user?.is_admin === true
}

/**
 * Get current user email from JWT
 * @returns User email or null
 */
export function getCurrentUserEmail(): string | null {
  const user = getCurrentUserFromJWT()
  return user?.email || null
}

/**
 * Check if current user is pending approval
 * @returns true if user status is pending, false otherwise
 */
export function isCurrentUserPending(): boolean {
  const user = getCurrentUserFromJWT()
  return user?.user_status === 'pending'
}

/**
 * Check if current user is deactivated
 * @returns true if user status is deactivated, false otherwise
 */
export function isCurrentUserDeactivated(): boolean {
  const user = getCurrentUserFromJWT()
  return user?.user_status === 'deactivated'
}

/**
 * Get current user status from JWT
 * @returns User status (pending, approved, rejected, deactivated)
 */
export function getCurrentUserStatus(): string | null {
  const user = getCurrentUserFromJWT()
  return user?.user_status || null
}

/**
 * Check if JWT is expired
 * @param token - JWT token string
 * @returns true if expired, false otherwise
 */
export function isJWTExpired(token: string): boolean {
  const payload = decodeJWT(token)
  if (!payload || !payload.exp) {
    return true
  }
  return Date.now() >= payload.exp * 1000
}
