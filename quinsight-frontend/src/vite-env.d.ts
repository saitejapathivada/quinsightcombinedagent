/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_FAQ_EXECUTION_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

