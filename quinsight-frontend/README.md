# Quinsight Frontend

A React-based analytics platform built with TypeScript, Vite, and Tailwind CSS for data visualization and query execution.

## 🚀 Quick Start

### Prerequisites

- **Node.js**: 18.x or higher
- **npm**: 9.x or higher

### Local Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd quinsight-frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Create environment file**
   Copy `.env.example` to `.env` and update with your values:
   ```bash
   cp .env.example .env
   ```
   
   Or create a `.env` file manually in the root directory:
   ```env
   # API Base URL (for FAQ questions and other endpoints)
   VITE_API_BASE_URL=https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod
   
   # Bedrock AgentCore Runtime Endpoint (for executing queries)
   VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT
   
   # Azure AD Configuration (for authentication)
   VITE_AZURE_TENANT_ID=your-tenant-id
   VITE_AZURE_CLIENT_ID=your-client-id
   VITE_AZURE_REDIRECT_URI=http://localhost:3000
   VITE_AZURE_API_SCOPE=your-api-scope
   
   # Azure AD Group IDs (for role-based access control)
   # These group IDs are used to determine which roles a user can access
   VITE_AZURE_GROUP_PERSONAL_LOANS=your-personal-loans-group-id
   VITE_AZURE_GROUP_CREDIT=your-credit-group-id
   ```

4. **Start development server**
   ```bash
   npm run dev
   ```
   
   The app will open at `http://localhost:3000`

## 📦 Available Scripts

```bash
# Development
npm run dev          # Start dev server (port 3000)

# Build
npm run build        # Build for production
npm run preview      # Preview production build

# Code Quality
npm run lint         # Run ESLint
npm run type-check   # TypeScript type checking
npm run format       # Format code with Prettier
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# API Base URL (for FAQ questions and other endpoints)
VITE_API_BASE_URL=https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod

# Bedrock AgentCore Runtime Endpoint (for executing queries)
VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT

# Azure AD Configuration (for authentication)
VITE_AZURE_TENANT_ID=your-tenant-id
VITE_AZURE_CLIENT_ID=your-client-id
VITE_AZURE_REDIRECT_URI=http://localhost:3000
VITE_AZURE_API_SCOPE=your-api-scope

# Azure AD Group IDs (for role-based access control)
# These group IDs are used to determine which roles a user can access
# Users must be members of these groups to see corresponding roles
VITE_AZURE_GROUP_PERSONAL_LOANS=your-personal-loans-group-id
VITE_AZURE_GROUP_CREDIT=your-credit-group-id
```

**Defaults (if not set in .env):**
- API Base URL: `https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod`
- Bedrock AgentCore: `https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT`

**Note:** 
- All API endpoints use Azure AD bearer token authentication
- Role-based access control requires Azure AD group IDs to be configured
- See [Authentication](#-authentication) and [Role-Based Access Control](#-role-based-access-control) sections below

## 🛠️ Tech Stack

- **Framework**: React 18.3.1 with TypeScript
- **Build Tool**: Vite 6.3.5
- **Styling**: Tailwind CSS v4
- **UI Components**: Radix UI + shadcn/ui
- **Charts**: Recharts 2.15.2
- **Icons**: Lucide React

## 📁 Project Structure

```
quinsight-frontend/
├── src/
│   ├── components/          # React components
│   │   ├── ui/              # shadcn/ui components
│   │   ├── Login.tsx        # Azure AD login component
│   │   ├── RoleSelection.tsx # Role selection screen
│   │   ├── Sidebar.tsx      # Left sidebar with FAQ/queries
│   │   ├── ResultsStack.tsx # Dashboard results display
│   │   └── ConversationVisualization.tsx  # Chat mode charts
│   ├── config/
│   │   ├── roles.ts         # Role configuration and mapping
│   │   └── api.ts           # API configuration
│   ├── services/
│   │   ├── api.ts           # API service layer
│   │   └── auth.ts          # Azure AD authentication service
│   ├── hooks/
│   │   └── useAppData.ts    # Custom hook for data fetching
│   ├── types/
│   │   └── api.ts           # TypeScript types
│   └── App.tsx              # Main application component
├── public/                  # Static assets
├── .env                     # Environment variables (create this)
├── .env.example             # Example environment variables
├── vite.config.ts           # Vite configuration
├── package.json             # Dependencies
├── API_SPECIFICATION.md     # API specification for backend team
├── PROJECT_STRUCTURE.md     # Detailed project structure
├── DEPLOY_TO_AMPLIFY.md     # Deployment guide
└── README.md                # This file
```

## ✨ Features

- **Azure AD Authentication**: Secure login with Microsoft Azure Active Directory
- **Role-Based Access Control**: Users select their role after login (Personal Loans, Credit, etc.)
- **Dashboard Mode**: Tabbed interface with data tables, charts, and insights
- **Conversation Mode**: Chat-like interface for query results
- **FAQ Integration**: Pre-defined queries filtered by selected role
- **Natural Language Queries**: Execute queries using Bedrock AgentCore
- **Real-time Charts**: Interactive charts using Recharts
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Dark Theme**: Modern dark UI

## 🔌 API Integration

The frontend uses the following API endpoints:

**API Base URL:** `https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod`

**Key Endpoints:**
- `GET /questions?activeRole={role}` - Get FAQ questions filtered by role
- `POST /session/create` - Create a new session
- `GET /session/metrics/{sessionId}` - Get session metrics
- `GET /queries/recent?activeRole={role}` - Get recent queries (user-specific, filtered by role)
- `GET /queries/saved?activeRole={role}` - Get saved queries (user-specific, filtered by role)

**Bedrock AgentCore Endpoint:** Direct calls to Bedrock for query execution
- Executes natural language queries
- Returns Server-Sent Events (SSE) streams
- Requires `activeRole` in request body

**Authentication:** All endpoints require Azure AD bearer token in `Authorization` header.

See [API_SPECIFICATION.md](./API_SPECIFICATION.md) for complete API specification and requirements.

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Kill process on port 3000 (Windows)
netstat -ano | findstr :3000
taskkill /PID <PID> /F

# Or use different port
npm run dev -- --port 3001
```

### Dependencies Issues
```bash
# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Environment Variables Not Loading
- Make sure `.env` file is in the root directory (same level as `package.json`)
- Restart the dev server after changing `.env`
- Variables must start with `VITE_` prefix

### API Connection Errors
- Check that `VITE_API_BASE_URL` and `VITE_BEDROCK_AGENTCORE_ENDPOINT` are correct in `.env`
- Verify backend API is running and CORS is configured
- Check browser console for specific error messages
- **Authentication**: Ensure Azure AD is properly configured (see Authentication section)
- **CORS Errors**: Some endpoints may show CORS errors - these are handled gracefully by the frontend, but backend should fix CORS configuration (see API_SPECIFICATION.md)

### Role Selection Not Working
- Ensure Azure AD groups are configured in `.env` (`VITE_AZURE_GROUP_PERSONAL_LOANS`, etc.)
- Verify user is a member of the Azure AD groups
- Check browser console for authentication errors
- If no groups are configured, all roles will be shown (for testing)

### Authentication

All API endpoints use Azure AD bearer token authentication.

**Setup Steps:**
1. **Azure AD App Registration:**
   - Create an app registration in Azure Portal
   - Configure redirect URIs:
     - `http://localhost:3000` (for development)
     - Your production domain (for deployment)
   - Note the Tenant ID, Client ID, and API scope

2. **Environment Variables:**
   - Set `VITE_AZURE_TENANT_ID` - Your Azure AD tenant ID
   - Set `VITE_AZURE_CLIENT_ID` - Your Azure AD app client ID
   - Set `VITE_AZURE_REDIRECT_URI` - Redirect URI (usually `http://localhost:3000` for dev)
   - Set `VITE_AZURE_API_SCOPE` - API scope (e.g., `api://your-api-id/.default`)

3. **Login Flow:**
   - Login is handled automatically via Microsoft Authentication Library (MSAL)
   - Users are redirected to Microsoft login page
   - After successful login, tokens are stored and used for API calls

### Role-Based Access Control

The application supports role-based access control (RBAC) using Azure AD groups.

**How It Works:**
1. User logs in with Azure AD
2. Application decodes the ID token to extract user's group memberships
3. User is shown a role selection screen with roles they have access to
4. Selected role is stored in session storage and used for all API calls
5. FAQ questions and queries are filtered based on the selected role

**Setup:**
1. **Create Azure AD Groups:**
   - Create groups in Azure AD (e.g., "Personal Loans Users", "Credit Users")
   - Add users to appropriate groups

2. **Configure Group IDs:**
   - Set `VITE_AZURE_GROUP_PERSONAL_LOANS` - Azure AD group ID for Personal Loans role
   - Set `VITE_AZURE_GROUP_CREDIT` - Azure AD group ID for Credit role
   - Add more groups as needed in `src/config/roles.ts`

3. **Role Configuration:**
   - Roles are defined in `src/config/roles.ts`
   - Each role maps to an Azure AD group ID
   - Users see only roles they have access to based on group membership

**Note:** If group IDs are not configured, all roles will be shown (for testing purposes).

## 📚 Additional Documentation

- **[SETUP_GUIDE.md](./SETUP_GUIDE.md)** - **START HERE** - Comprehensive setup guide for new team members
- **[API_SPECIFICATION.md](./API_SPECIFICATION.md)** - Complete API specification for backend team (endpoints, CORS, authentication, role-based filtering)
- **[PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md)** - Detailed project structure and organization
- **[DEPLOY_TO_AMPLIFY.md](./DEPLOY_TO_AMPLIFY.md)** - Step-by-step AWS Amplify deployment guide
- See `src/` folder for component documentation in code comments

## 🚀 Deployment

### Build for Production
```bash
npm run build
```

This creates a `build/` folder with production-ready files.

### AWS Amplify Deployment
The project is configured for AWS Amplify. See the deployment guide in your AWS Console.

## 📝 Development Notes

- The app runs on port **3000** by default
- Build output goes to `build/` directory
- TypeScript strict mode is enabled
- ESLint and Prettier are configured

## 🤝 Contributing

1. Create a feature branch from `main`
2. Make your changes
3. Test locally
4. Commit and push to your branch
5. Create a pull request

