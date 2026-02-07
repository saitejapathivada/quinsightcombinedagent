/**
 * Authentication Service (No SSO)
 *
 * Simplified auth service that bypasses Azure AD SSO.
 * All users are treated as authenticated with a default role.
 */

const DEFAULT_USER = {
  name: 'Quinsight User',
  email: 'user@quinsight.local',
  username: 'quinsight-user',
};

const DEFAULT_ROLE = {
  id: 'personal_loans',
  name: 'Personal Loans',
  description: 'Access to personal loans data and analytics',
};

/**
 * No-op MSAL initialization (kept for API compatibility)
 */
export async function initializeMsal(): Promise<void> {
  console.log('Auth: SSO disabled, using default user');
}

export function getMsalInstance(): null {
  return null;
}

export async function login(): Promise<void> {
  // No-op: always authenticated
}

export async function handleRedirectPromise(): Promise<null> {
  return null;
}

export function getAccount(): { username: string; name: string } {
  return { username: DEFAULT_USER.email, name: DEFAULT_USER.name };
}

export function isAuthenticated(): boolean {
  return true;
}

export async function getAccessToken(): Promise<string | null> {
  // No token needed - proxy Lambda handles auth
  return null;
}

export async function logout(): Promise<void> {
  sessionStorage.clear();
  localStorage.clear();
  window.location.href = window.location.origin;
}

export function getUserInfo(): {
  name?: string;
  email?: string;
  username?: string;
} {
  return DEFAULT_USER;
}

export function getUserGroups(): string[] {
  // Return all groups so all roles are available
  return [];
}

export function getSelectedRole(): { id: string; name: string; description?: string } {
  const stored = sessionStorage.getItem('selectedRole');
  if (stored) {
    try {
      return JSON.parse(stored);
    } catch {
      // fall through
    }
  }
  return DEFAULT_ROLE;
}

export function setSelectedRole(role: { id: string; name: string; description?: string }): void {
  sessionStorage.setItem('selectedRole', JSON.stringify(role));
}

export function clearSelectedRole(): void {
  sessionStorage.removeItem('selectedRole');
}

export function hasSelectedRole(): boolean {
  return true;
}

export function getUserOid(): string {
  return 'default-user';
}
