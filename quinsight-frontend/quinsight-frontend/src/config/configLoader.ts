/**
 * Configuration Loader
 * 
 * Loads configuration from environment variables
 * Supports JSON parsing for roles configuration
 */

export interface AzureConfig {
  tenantId: string;
  clientId: string;
  redirectUri?: string;
  authority?: string;
  apiScope?: string;
}

export interface RoleConfig {
  id: string;
  name: string;
  description: string;
  azureGroupId?: string;
  icon?: string;
}

export interface AppConfig {
  azure: AzureConfig;
  roles: RoleConfig[];
}

let cachedConfig: AppConfig | null = null;

/**
 * Load configuration from environment variables
 */
export function loadConfig(): AppConfig {
  // Return cached config if already loaded
  if (cachedConfig) {
    return cachedConfig;
  }

  const tenantId = import.meta.env.VITE_AZURE_TENANT_ID || '';
  const clientId = import.meta.env.VITE_AZURE_CLIENT_ID || '';

  if (!tenantId || !clientId) {
    console.log('Azure AD not configured - SSO disabled');
  }

  const authority = import.meta.env.VITE_AZURE_AUTHORITY || 
    `https://login.microsoftonline.com/${tenantId}`;
  const apiScope = import.meta.env.VITE_AZURE_API_SCOPE || 
    `api://${clientId}/Quinstreet.Read`;

  // Get roles from JSON env var
  const rolesJson = import.meta.env.VITE_AZURE_ROLES_JSON;
  let roles: RoleConfig[] = [];
  
  if (rolesJson) {
    try {
      roles = JSON.parse(rolesJson);
      console.log('Roles loaded from VITE_AZURE_ROLES_JSON');
    } catch (error) {
      console.error('Failed to parse VITE_AZURE_ROLES_JSON:', error);
    }
  }

  // Default roles when no config is provided
  if (roles.length === 0) {
    roles = [
      { id: 'personal_loans', name: 'Personal Loans', description: 'Access to personal loans data and analytics' },
      { id: 'credit', name: 'Credit', description: 'Access to credit data and analytics' },
    ];
    console.log('Using default roles (no VITE_AZURE_ROLES_JSON)');
  }

  cachedConfig = {
    azure: {
      tenantId,
      clientId,
      redirectUri: import.meta.env.VITE_AZURE_REDIRECT_URI,
      authority,
      apiScope,
    },
    roles,
  };

  console.log('Configuration loaded from environment variables');
  return cachedConfig;
}

/**
 * Get cached config (synchronous - calls loadConfig if not cached)
 */
export function getConfig(): AppConfig {
  if (!cachedConfig) {
    return loadConfig();
  }
  return cachedConfig;
}

/**
 * Clear cached config (useful for testing)
 */
export function clearConfigCache(): void {
  cachedConfig = null;
}
