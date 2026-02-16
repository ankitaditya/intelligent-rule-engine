/**
 * User Service
 * Handles all user management and approval operations via backend endpoints
 */

import { apiClient } from './apiClient'

export type UserStatus = 'pending' | 'approved' | 'rejected' | 'deactivated'

export interface User {
  id: string
  email: string
  display_name: string
  status: UserStatus
  is_admin: boolean
  approved_by?: string | null
  approved_at?: string | null
  created_at: string
  last_login?: string | null
}

export interface UserListResponse {
  users: User[]
  total: number
}

export interface CurrentUser extends User {}

export class UserService {
  private static readonly BASE_URL = '/api/v1/users'

  /**
   * Get current authenticated user's information
   * @returns Current user info
   */
  static async getCurrentUser(): Promise<CurrentUser> {
    try {
      const response = await apiClient.get<CurrentUser>(`${this.BASE_URL}/me`)
      return response.data
    } catch (error) {
      console.error('Failed to get current user:', error)
      throw error
    }
  }

  /**
   * List all users (admin-only)
   * @param statusFilter - Optional filter by status
   * @param limit - Maximum number of results (1-1000)
   * @returns List of users and total count
   */
  static async listUsers(statusFilter?: UserStatus, limit: number = 100): Promise<UserListResponse> {
    try {
      const params = new URLSearchParams()
      if (statusFilter) {
        params.append('status_filter', statusFilter)
      }
      params.append('limit', limit.toString())

      const url = `${this.BASE_URL}?${params.toString()}`
      const response = await apiClient.get<UserListResponse>(url)
      return response.data
    } catch (error) {
      console.error('Failed to list users:', error)
      throw error
    }
  }

  /**
   * Get users by status (admin-only)
   * @param status - User status to filter by
   * @returns List of users with given status
   */
  static async getUsersByStatus(status: UserStatus): Promise<User[]> {
    const response = await this.listUsers(status, 1000)
    return response.users
  }

  /**
   * Approve a pending user (admin-only)
   * @param email - User email to approve
   * @returns Updated user info
   */
  static async approveUser(email: string): Promise<User> {
    try {
      const response = await apiClient.post<User>(`${this.BASE_URL}/${email}/approve`)
      return response.data
    } catch (error) {
      console.error(`Failed to approve user ${email}:`, error)
      throw error
    }
  }

  /**
   * Reject a pending user (admin-only)
   * @param email - User email to reject
   * @returns Updated user info
   */
  static async rejectUser(email: string): Promise<User> {
    try {
      const response = await apiClient.post<User>(`${this.BASE_URL}/${email}/reject`)
      return response.data
    } catch (error) {
      console.error(`Failed to reject user ${email}:`, error)
      throw error
    }
  }

  /**
   * Deactivate an approved user (admin-only)
   * @param email - User email to deactivate
   * @returns Updated user info
   */
  static async deactivateUser(email: string): Promise<User> {
    try {
      const response = await apiClient.post<User>(`${this.BASE_URL}/${email}/deactivate`)
      return response.data
    } catch (error) {
      console.error(`Failed to deactivate user ${email}:`, error)
      throw error
    }
  }

  /**
   * Approve multiple users (admin-only)
   * @param emails - Array of user emails to approve
   * @returns List of updated users
   */
  static async approveMultipleUsers(emails: string[]): Promise<User[]> {
    try {
      const results = await Promise.all(emails.map(email => this.approveUser(email)))
      return results
    } catch (error) {
      console.error('Failed to approve multiple users:', error)
      throw error
    }
  }

  /**
   * Reject multiple users (admin-only)
   * @param emails - Array of user emails to reject
   * @returns List of updated users
   */
  static async rejectMultipleUsers(emails: string[]): Promise<User[]> {
    try {
      const results = await Promise.all(emails.map(email => this.rejectUser(email)))
      return results
    } catch (error) {
      console.error('Failed to reject multiple users:', error)
      throw error
    }
  }

  /**
   * Get formatted user status display
   * @param status - User status
   * @returns Formatted display text
   */
  static getStatusLabel(status: UserStatus): string {
    const labels: Record<UserStatus, string> = {
      pending: 'Pending Approval',
      approved: 'Approved',
      rejected: 'Rejected',
      deactivated: 'Deactivated'
    }
    return labels[status] || status
  }

  /**
   * Get status color for display
   * @param status - User status
   * @returns Color class name
   */
  static getStatusColor(status: UserStatus): string {
    const colors: Record<UserStatus, string> = {
      pending: 'yellow',
      approved: 'green',
      rejected: 'red',
      deactivated: 'gray'
    }
    return colors[status] || 'gray'
  }
}
