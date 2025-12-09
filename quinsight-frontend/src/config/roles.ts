/**
 * Application Roles Configuration
 * 
 * Defines the roles available in the application and maps them to Azure AD groups
 */

export interface ApplicationRole {
  id: string;           // Unique role ID (e.g., 'personal_loans', 'credit')
  name: string;         // Display name (e.g., 'Personal Loans', 'Credit')
  description: string;  // Role description
  azureGroupId?: string; // Azure AD group ID/name (from env var)
  icon?: string;        // Optional icon name
}

/**
 * All available application roles
 * Add new roles here as needed
 */
export const APPLICATION_ROLES: ApplicationRole[] = [
  {
    id: 'personal_loans',
    name: 'Personal Loans',
    description: 'Access to personal loans data and analytics',
    azureGroupId: import.meta.env.VITE_AZURE_GROUP_PERSONAL_LOANS,
  },
  {
    id: 'credit',
    name: 'Credit',
    description: 'Access to credit data and analytics',
    azureGroupId: import.meta.env.VITE_AZURE_GROUP_CREDIT,
  },
  // Add more roles as needed
];

/**
 * Get roles that user has access to based on their Azure AD groups
 * 
 * @param userGroups - Array of Azure AD group IDs/names from user's token
 * @returns Array of ApplicationRole that the user has access to
 */
export function getAvailableRoles(userGroups: string[]): ApplicationRole[] {
  // If no groups configured, return all roles (for development/testing)
  if (APPLICATION_ROLES.every(role => !role.azureGroupId)) {
    console.warn('No Azure AD groups configured for roles. Returning all roles for testing.');
    return APPLICATION_ROLES;
  }

  return APPLICATION_ROLES.filter(role => {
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
  return APPLICATION_ROLES.find(role => role.id === roleId);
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

