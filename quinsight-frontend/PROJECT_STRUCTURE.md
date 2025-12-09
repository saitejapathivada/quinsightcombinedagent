# 📁 Production Project Structure

## Overview
This document describes the production-level folder structure for the Quinsight Frontend project.

---

## 🗂️ Directory Structure

```
Quinsight_frontend/
├── src/                        # Source code
│   ├── components/            # React components
│   │   ├── ui/               # UI components (shadcn/ui)
│   │   │   └── (50+ component files)
│   │   ├── utils/            # Utility components
│   │   │   └── formatters.ts
│   │   ├── figma/            # Figma-related components
│   │   │   └── ImageWithFallback.tsx
│   │   ├── ConversationVisualization.tsx
│   │   ├── ExecutionStepper.tsx
│   │   ├── Header.tsx
│   │   ├── Login.tsx          # Azure AD login component
│   │   ├── QueryInput.tsx
│   │   ├── ResultsStack.tsx
│   │   ├── RightRail.tsx
│   │   ├── RoleSelection.tsx # Role selection screen
│   │   ├── SessionTracing.tsx
│   │   ├── Sidebar.tsx
│   │   └── SystemHealthDashboard.tsx
│   ├── config/               # Configuration files
│   │   ├── api.ts            # API configuration
│   │   └── roles.ts          # Role configuration and mapping
│   ├── hooks/                # Custom React hooks
│   │   └── useAppData.ts     # Data fetching hook
│   ├── services/             # API service layer
│   │   ├── api.ts            # API service functions
│   │   └── auth.ts           # Azure AD authentication service
│   ├── types/                # TypeScript type definitions
│   │   └── api.ts            # API type interfaces
│   ├── guidelines/           # Development guidelines
│   │   └── Guidelines.md
│   ├── styles/               # Global styles
│   │   └── globals.css
│   ├── App.tsx               # Main app component
│   ├── main.tsx              # Entry point
│   ├── index.css             # Global CSS
│   ├── vite-env.d.ts         # Vite environment types
│   ├── Attributions.md       # Component attributions
│   ├── QUINSIGHT_SPECIFICATIONS.md  # App specifications
│   └── REBUILD_SPECIFICATION.md    # Rebuild specifications
│
├── public/                     # Static assets
│   └── vite.svg               # Logo/icon
│
├── Quinsight PL/              # Original Figma code (backup)
│   └── (original Figma-generated code)
│
├── build/                      # Production build output (generated)
│
├── node_modules/               # Dependencies (generated)
│
├── .gitignore                 # Git ignore rules
├── .env.example               # Example environment variables
├── .eslintrc.cjs              # ESLint configuration
├── .prettierrc                # Prettier configuration
├── amplify.yml                # AWS Amplify configuration
├── index.html                 # HTML entry point
├── package.json               # Dependencies and scripts
├── package-lock.json          # Lock file (generated)
├── tsconfig.json              # TypeScript configuration
├── tsconfig.node.json         # TypeScript node configuration
├── tailwind.config.js         # Tailwind CSS configuration
├── vite.config.ts             # Vite configuration
├── README.md                  # Project overview
├── SETUP_GUIDE.md             # Comprehensive setup guide
├── API_SPECIFICATION.md       # API specification for backend team
├── DEPLOY_TO_AMPLIFY.md       # AWS Amplify deployment guide
└── PROJECT_STRUCTURE.md       # This file
```

---

## 📋 Key Files Explanation

### Configuration Files

#### `package.json`
- Defines project dependencies
- Contains npm scripts (dev, build, preview)
- Specifies Node.js and npm version requirements

#### `vite.config.ts`
- Vite build tool configuration
- Path aliases (`@/` maps to `src/`)
- Build optimization settings
- Development server configuration

#### `tsconfig.json`
- TypeScript compiler configuration
- Path aliases for imports
- Strict type checking settings

#### `amplify.yml`
- AWS Amplify build configuration
- Build commands and settings
- Security headers
- Routing configuration

#### `tailwind.config.js`
- Tailwind CSS configuration
- Content paths for purging
- Theme customization

### Source Code Organization

#### `src/services/api.ts`
- API service layer for backend communication
- Functions for query execution, FAQ, session management
- Error handling and response transformation
- SSE stream handling for Bedrock responses

#### `src/services/auth.ts`
- Azure AD authentication using MSAL
- Token management and refresh
- User information extraction
- Role selection and storage

#### `src/types/api.ts`
- TypeScript interfaces for API requests/responses
- Type definitions for data structures

#### `src/config/api.ts`
- API configuration and base URLs
- Environment variable handling

#### `src/config/roles.ts`
- Application role definitions
- Azure AD group mapping
- Role access control functions

#### `src/components/`
- Main application components
- UI component library (shadcn/ui)
- Utility components and formatters
- **Login.tsx**: Azure AD authentication UI
- **RoleSelection.tsx**: Role selection screen after login

#### `src/hooks/useAppData.ts`
- Custom React hook for data fetching
- Only fetches data after authentication and role selection
- Manages FAQ queries, recent queries, saved queries, metrics

#### `src/QUINSIGHT_SPECIFICATIONS.md`
- Complete application specifications
- Design system and architecture details

#### `src/REBUILD_SPECIFICATION.md`
- Rebuild specifications and guidelines
- File structure templates

---

## 🔄 Migration Status

✅ **Migration Complete**: The code has been migrated from the Figma package to the production structure.

The `Quinsight PL/` folder contains the original Figma code and is kept as a backup. It's excluded from Git via `.gitignore` and can be removed once you're confident everything is working correctly.

### Current Status
- ✅ Source code migrated to `src/`
- ✅ Components organized and refactored
- ✅ API service layer implemented
- ✅ Type definitions created
- ✅ Mock data removed, ready for backend integration
- ✅ AWS Amplify configuration ready
- ⚠️ `Quinsight PL/` folder can be removed after final verification

---

## 🚀 Development Workflow

### Local Development
```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Code Quality
```bash
# Lint code
npm run lint

# Type check
npm run type-check

# Format code
npm run format
```

### Deployment
1. Push code to Git repository
2. AWS Amplify automatically builds and deploys
3. App is live at AWS Amplify URL

---

## 📦 Dependencies

### Core
- **React 18.3.1** - UI framework
- **TypeScript** - Type safety
- **Vite 6.3.5** - Build tool

### UI Components
- **Radix UI** - Accessible component primitives
- **Tailwind CSS** - Utility-first CSS framework
- **Lucide React** - Icon library

### Charts
- **Recharts** - Chart library

### Development
- **ESLint** - Code linting
- **Prettier** - Code formatting
- **TypeScript** - Type checking

---

## 🔒 Security

### Security Headers
Configured in `amplify.yml`:
- X-Content-Type-Options
- X-Frame-Options
- X-XSS-Protection
- Referrer-Policy
- Permissions-Policy

### Environment Variables
- Store secrets in `.env` (not committed)
- Use `VITE_` prefix for Vite env variables
- Configure in AWS Amplify Console for production

---

## 🎯 Best Practices

### Code Organization
- **Components**: `src/components/` (main components, UI library, utilities)
- **Services**: `src/services/` (API service layer)
- **Types**: `src/types/` (TypeScript interfaces)
- **Config**: `src/config/` (configuration files)
- **Styles**: `src/styles/` (global styles)
- **Path Aliases**: Use `@/` for `src/` (configured in `vite.config.ts`)

### Git Workflow
- Use meaningful commit messages
- Keep commits focused
- Review code before merging
- Use branches for features

### Performance
- Code splitting with Vite
- Lazy loading components
- Optimize images
- Minimize bundle size

---

## 📝 Notes

- The `Quinsight PL/` folder is in `.gitignore`
- Keep it as backup until migration is complete
- Remove it after successful migration and testing
- All production files are in the root directory

---

## 🆘 Troubleshooting

### Common Issues
1. **Import errors**: Check path aliases in `vite.config.ts`
2. **Build errors**: Verify TypeScript configuration
3. **Style issues**: Check Tailwind configuration
4. **Deployment issues**: Review `amplify.yml` settings

### Getting Help
- Check `README.md` for project overview
- Review `src/QUINSIGHT_SPECIFICATIONS.md` for app details
- Review `src/REBUILD_SPECIFICATION.md` for architecture
- Review error messages carefully
- Search Stack Overflow
- Check official documentation

---

**Last Updated**: December 2025

