/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_BEDROCK_AGENTCORE_ENDPOINT?: string;
  // Azure AD Configuration
  readonly VITE_AZURE_TENANT_ID?: string;
  readonly VITE_AZURE_CLIENT_ID?: string;
  readonly VITE_AZURE_REDIRECT_URI?: string;
  readonly VITE_AZURE_AUTHORITY?: string;
  readonly VITE_AZURE_API_SCOPE?: string;
  readonly VITE_AZURE_GROUP_PERSONAL_LOANS?: string;
  readonly VITE_AZURE_GROUP_CREDIT?: string;
  // Application Configuration
  readonly VITE_MAX_RECENT_QUERIES?: string;
  readonly VITE_API_TIMEOUT?: string;
  readonly VITE_MAX_RETRIES?: string;
  readonly VITE_RETRY_DELAY?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

