/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_BEDROCK_AGENTCORE_ENDPOINT?: string;
  readonly VITE_AWS_ACCESS_KEY_ID?: string;
  readonly VITE_AWS_SECRET_ACCESS_KEY?: string;
  readonly VITE_AWS_SESSION_TOKEN?: string;
  // Legacy support (without VITE_ prefix - won't work in browser, but kept for reference)
  readonly AWS_ACCESS_KEY_ID?: string;
  readonly AWS_SECRET_ACCESS_KEY?: string;
  readonly AWS_SESSION_TOKEN?: string;
  // Azure AD Configuration
  readonly VITE_AZURE_TENANT_ID?: string;
  readonly VITE_AZURE_CLIENT_ID?: string;
  readonly VITE_AZURE_REDIRECT_URI?: string;
  readonly VITE_AZURE_AUTHORITY?: string;
  readonly VITE_AZURE_API_SCOPE?: string;
  readonly VITE_AZURE_GROUP_PERSONAL_LOANS?: string;
  readonly VITE_AZURE_GROUP_CREDIT?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

