/**
 * Azure AD Authentication Service
 * 
 * Handles authentication with Azure AD using MSAL (Microsoft Authentication Library)
 */

import { PublicClientApplication, AccountInfo, AuthenticationResult } from '@azure/msal-browser';
import { loadConfig } from '../config/configLoader';

// Cached Azure config (loaded on initialization)
let azureConfig: { tenantId: string; clientId: string; redirectUri?: string; authority?: string; apiScope?: string } | null = null;

// For redirect URI: use window.location.origin for local development (localhost)
// Only use env variable if it's explicitly set and not a placeholder
const getRedirectUri = (configRedirectUri?: string): string => {
  const envRedirectUri = import.meta.env.VITE_AZURE_REDIRECT_URI;
  const currentOrigin = window.location.origin;
  
  // If running on localhost, always use current origin (works for any port)
  if (currentOrigin.includes('localhost') || currentOrigin.includes('127.0.0.1')) {
    return currentOrigin;
  }
  
  // Use config value if provided
  if (configRedirectUri && !configRedirectUri.includes('your-cloudfront-domain')) {
    return configRedirectUri;
  }
  
  // For production, use env variable if set, otherwise use current origin
  if (envRedirectUri && !envRedirectUri.includes('your-cloudfront-domain')) {
    return envRedirectUri;
  }
  
  return currentOrigin;
};

// Helper to get API scope (with fallback)
const getApiScope = (): string => {
  if (azureConfig?.apiScope) {
    return azureConfig.apiScope;
  }
  // Fallback to env or default
  const fallbackClientId = azureConfig?.clientId || import.meta.env.VITE_AZURE_CLIENT_ID || '';
  return import.meta.env.VITE_AZURE_API_SCOPE || `api://${fallbackClientId}/Quinstreet.Read`;
};

// Create MSAL instance
let msalInstance: PublicClientApplication | null = null;

// Track initialization promise to prevent multiple initializations
let initializationPromise: Promise<PublicClientApplication> | null = null;

/**
 * Initialize MSAL instance (async - must be awaited)
 */
export async function initializeMsal(): Promise<PublicClientApplication> {
  // If already initialized, return the instance
  if (msalInstance) {
    return msalInstance;
  }
  
  // If initialization is in progress, wait for it
  if (initializationPromise) {
    return initializationPromise;
  }
  
  // Start initialization
  initializationPromise = (async () => {
    // Load configuration (now synchronous)
    const config = loadConfig();
    azureConfig = config.azure;
    
    const tenantId = azureConfig.tenantId;
    const clientId = azureConfig.clientId;
    const authority = azureConfig.authority || `https://login.microsoftonline.com/${tenantId}`;
    const redirectUri = getRedirectUri(azureConfig.redirectUri);
    
    if (!clientId || !tenantId) {
      throw new Error('Azure AD configuration is missing. Please set VITE_AZURE_TENANT_ID and VITE_AZURE_CLIENT_ID environment variables.');
    }
    
    // Log redirect URI for debugging
    console.log('Azure AD Redirect URI:', redirectUri);
    console.log('Current origin:', window.location.origin);
    
    const msalConfig = {
      auth: {
        clientId: clientId,
        authority: authority,
        redirectUri: redirectUri,
      },
      cache: {
        cacheLocation: 'sessionStorage',
        storeAuthStateInCookie: false,
      },
    };
    
    msalInstance = new PublicClientApplication(msalConfig);
    await msalInstance.initialize();
    console.log('MSAL initialized successfully');
    return msalInstance;
  })();
  
  return initializationPromise;
}

/**
 * Get MSAL instance (synchronous - assumes already initialized)
 */
export function getMsalInstance(): PublicClientApplication {
  if (!msalInstance) {
    throw new Error('MSAL not initialized. Call initializeMsal() first.');
  }
  return msalInstance;
}

/**
 * Login redirect - redirects user to Azure AD login page
 */
export async function login(): Promise<void> {
  const msal = getMsalInstance();
  const apiScope = getApiScope();
  
  const loginRequest = {
    scopes: ['openid', 'profile', 'email', apiScope],
    prompt: 'select_account', // Force account selection
  };

  try {
    await msal.loginRedirect(loginRequest);
  } catch (error) {
    console.error('Login error:', error);
    throw error;
  }
}

/**
 * Handle redirect response after Azure AD login
 */
export async function handleRedirectPromise(): Promise<AuthenticationResult | null> {
  const msal = getMsalInstance();
  
  try {
    console.log('Handling redirect promise...');
    const response = await msal.handleRedirectPromise();
    
    if (response) {
      console.log('Redirect response received:', {
        account: response.account?.username,
        accessToken: response.accessToken ? 'Present' : 'Missing',
      });
    } else {
      console.log('No redirect response (user not returning from Azure AD)');
    }
    
    return response;
  } catch (error) {
    console.error('Redirect handling error:', error);
    return null;
  }
}

/**
 * Get current authenticated account
 */
export function getAccount(): AccountInfo | null {
  const msal = getMsalInstance();
  const accounts = msal.getAllAccounts();
  return accounts.length > 0 ? accounts[0] : null;
}

/**
 * Check if user is authenticated
 */
export function isAuthenticated(): boolean {
  const account = getAccount();
  return account !== null;
}

/**
 * Get access token silently (from cache or refresh)
 */
export async function getAccessToken(): Promise<string | null> {
  const msal = getMsalInstance();
  const account = getAccount();
  const apiScope = getApiScope();

  if (!account) {
    return null;
  }

  const tokenRequest = {
    scopes: ['openid', 'profile', 'email', apiScope],
    account: account,
  };

  try {
    const response = await msal.acquireTokenSilent(tokenRequest);
    return response.accessToken;
  } catch (error) {
    console.error('Token acquisition error:', error);
    // If silent token acquisition fails, try interactive
    try {
      await msal.acquireTokenRedirect(tokenRequest);
      return null; // Will redirect, so return null
    } catch (redirectError) {
      console.error('Token redirect error:', redirectError);
      return null;
    }
  }
}

/**
 * Logout - clears session and redirects to Azure AD logout
 */
export async function logout(): Promise<void> {
  const msal = getMsalInstance();
  const account = getAccount();

  if (account) {
    try {
      // Use current origin for logout redirect (works for both local and production)
      const logoutRedirectUri = window.location.origin;
      
      await msal.logoutRedirect({
        account: account,
        postLogoutRedirectUri: logoutRedirectUri,
      });
    } catch (error) {
      console.error('Logout error:', error);
      // Fallback: clear local storage
      sessionStorage.clear();
      localStorage.removeItem('isAuthenticated');
      window.location.href = window.location.origin;
    }
  } else {
    // No account, just clear local storage
    sessionStorage.clear();
    localStorage.removeItem('isAuthenticated');
  }
}

/**
 * Get user information from account
 */
export function getUserInfo(): {
  name?: string;
  email?: string;
  username?: string;
} | null {
  const account = getAccount();
  if (!account) {
    return null;
  }

  return {
    name: account.name || undefined,
    email: account.username || undefined,
    username: account.username || undefined,
  };
}

/**
 * Check if user belongs to a specific Azure AD group
 * Note: This requires the app to have group claims configured in Azure AD
 */
export function getUserGroups(): string[] {
  const account = getAccount();
  if (!account || !account.idTokenClaims) {
    return [];
  }

  // Groups can be in different claims depending on Azure AD configuration
  const groups = 
    (account.idTokenClaims.groups as string[]) ||
    (account.idTokenClaims['groups'] as string[]) ||
    [];

  return Array.isArray(groups) ? groups : [];
}

/**
 * Get selected role from session storage
 */
export function getSelectedRole(): { id: string; name: string; description?: string } | null {
  try {
    const roleStr = sessionStorage.getItem('selectedRole');
    if (roleStr) {
      return JSON.parse(roleStr);
    }
  } catch (error) {
    console.error('Error reading selected role:', error);
  }
  return null;
}

/**
 * Save selected role to session storage
 */
export function setSelectedRole(role: { id: string; name: string; description?: string }): void {
  try {
    sessionStorage.setItem('selectedRole', JSON.stringify(role));
  } catch (error) {
    console.error('Error saving selected role:', error);
  }
}

/**
 * Clear selected role from session storage
 */
export function clearSelectedRole(): void {
  sessionStorage.removeItem('selectedRole');
}

/**
 * Check if a role is currently selected
 */
export function hasSelectedRole(): boolean {
  return getSelectedRole() !== null;
}

/**
 * Get user's Object ID (oid) from JWT token claims
 */
export function getUserOid(): string | null {
  const account = getAccount();
  if (!account || !account.idTokenClaims) {
    return null;
  }

  // Extract oid from ID token claims
  const oid = account.idTokenClaims.oid as string | undefined;
  return oid || null;
}

