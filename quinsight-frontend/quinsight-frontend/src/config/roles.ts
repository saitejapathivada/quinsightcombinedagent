/**
 * Application Roles Configuration
 * 
 * Defines the roles available in the application and maps them to Azure AD groups
 * Roles are loaded from environment variables (see configLoader.ts)
 */

import { type RoleConfig, getConfig } from './configLoader';

// Re-export RoleConfig as ApplicationRole for backward compatibility
export type ApplicationRole = RoleConfig;

/**
 * Get all available application roles from configuration
 */
export function getApplicationRoles(): ApplicationRole[] {
  try {
    const config = getConfig();
    return config.roles;
  } catch (error) {
    console.error('Error getting application roles:', error);
    return [];
  }
}

/**
 * Get roles that user has access to based on their Azure AD groups
 * 
 * @param userGroups - Array of Azure AD group IDs/names from user's token
 * @returns Array of ApplicationRole that the user has access to
 */
export function getAvailableRoles(userGroups: string[]): ApplicationRole[] {
  const roles = getApplicationRoles();
  
  // If no groups configured, return all roles (for development/testing)
  if (roles.every(role => !role.azureGroupId)) {
    console.warn('No Azure AD groups configured for roles. Returning all roles for testing.');
    return roles;
  }

  return roles.filter(role => {
    // If role has no Azure group configured, don't include it
    if (!role.azureGroupId) {
      return false;
    }
    // Check if user belongs to the role's Azure AD group
    return userGroups.includes(role.azureGroupId);
  });
}

/**
 * Get role by ID
 */
export function getRoleById(roleId: string): ApplicationRole | undefined {
  const roles = getApplicationRoles();
  return roles.find(role => role.id === roleId);
}

/**
 * Check if user has access to a specific role
 */
export function hasAccessToRole(userGroups: string[], roleId: string): boolean {
  const role = getRoleById(roleId);
  if (!role || !role.azureGroupId) {
    return false;
  }
  return userGroups.includes(role.azureGroupId);
}

