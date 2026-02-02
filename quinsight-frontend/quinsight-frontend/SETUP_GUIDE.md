# 🚀 Setup Guide for New Team Members

This guide will help you get the Quinsight Frontend application running locally without assistance.

---

## ✅ Prerequisites Checklist

Before you start, ensure you have:

- [ ] **Node.js 18.x or higher** installed
- [ ] **npm 9.x or higher** installed
- [ ] **Git** installed
- [ ] **Access to Azure AD** (for authentication configuration)
- [ ] **Access to backend API endpoints** (for API calls)

---

## 📋 Step-by-Step Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd quinsight-frontend
```

### 2. Install Dependencies

```bash
npm install
```

This will install all required packages including:
- React and TypeScript
- Vite (build tool)
- Tailwind CSS
- Azure MSAL (for authentication)
- UI components (shadcn/ui)
- Charts library (Recharts)

### 3. Configure Environment Variables

Create a `.env` file in the root directory (same level as `package.json`):

```bash
# Copy from example (if available)
cp .env.example .env

# Or create manually
```

**Required Environment Variables:**

```env
# API Base URL (for FAQ questions and other endpoints)
VITE_API_BASE_URL=https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod

# Bedrock AgentCore Runtime Endpoint (for executing queries)
VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT

# Azure AD Configuration (get from Azure Portal)
VITE_AZURE_TENANT_ID=your-tenant-id
VITE_AZURE_CLIENT_ID=your-client-id
VITE_AZURE_REDIRECT_URI=http://localhost:3000
VITE_AZURE_API_SCOPE=api://your-api-id/.default

# Azure AD Group IDs (for role-based access control)
VITE_AZURE_GROUP_PERSONAL_LOANS=your-personal-loans-group-id
VITE_AZURE_GROUP_CREDIT=your-credit-group-id
```

**Where to Get These Values:**

1. **Azure AD Values** (from Azure Portal):
   - Go to Azure Portal > Azure Active Directory > App registrations
   - Find your app registration
   - **Tenant ID**: Found in "Overview" section
   - **Client ID**: Found in "Overview" section (Application ID)
   - **API Scope**: Found in "Expose an API" section (format: `api://client-id/scope-name`)
   - **Group IDs**: Go to Azure AD > Groups, select group, copy "Object ID"

2. **Redirect URI**:
   - Must match what's configured in Azure AD app registration
   - For local dev: `http://localhost:3000`
   - Add this in Azure Portal > App registrations > Authentication > Redirect URIs

### 4. Start Development Server

```bash
npm run dev
```

The application will open at `http://localhost:3000`

---

## 🔐 Azure AD Setup (First Time)

If you're setting up Azure AD for the first time:

### Step 1: Create App Registration

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** > **App registrations**
3. Click **New registration**
4. Fill in:
   - **Name**: Quinsight Frontend
   - **Supported account types**: Your organization only
   - **Redirect URI**: `http://localhost:3000` (Single-page application)
5. Click **Register**

### Step 2: Configure Redirect URIs

1. In your app registration, go to **Authentication**
2. Under **Single-page application**, add:
   - `http://localhost:3000` (for development)
   - Your production URL (for deployment)
3. Click **Save**

### Step 3: Expose API (if needed)

1. Go to **Expose an API**
2. Set **Application ID URI** (if not set)
3. Add a scope (e.g., `Quinstreet.Read`)
4. Note the full scope: `api://your-client-id/Quinstreet.Read`

### Step 4: Create Groups for Roles

1. Go to **Azure Active Directory** > **Groups**
2. Create groups for each role:
   - "Personal Loans Users" (or similar)
   - "Credit Users" (or similar)
3. Add users to appropriate groups
4. Copy the **Object ID** of each group for `.env` file

---

## 🧪 Testing the Setup

### 1. Verify Environment Variables

Check that all variables are loaded:
- Open browser console (F12)
- Look for "API Configuration" log message
- Verify all URLs and IDs are correct

### 2. Test Authentication

1. Start the app: `npm run dev`
2. You should see a login screen
3. Click "Sign in with Microsoft"
4. After login, you should see the role selection screen
5. Select a role to proceed to the dashboard

### 3. Test API Calls

1. After selecting a role, check browser console
2. Look for API calls to `/questions?activeRole=...`
3. Verify FAQ questions appear in the sidebar
4. Try executing a query to test Bedrock endpoint

---

## 🐛 Common Issues & Solutions

### Issue: "Port 3000 already in use"

**Solution:**
```bash
# Windows
netstat -ano | findstr :3000
taskkill /PID <PID> /F

# Or use different port
npm run dev -- --port 3001
```

### Issue: "Environment variables not loading"

**Solutions:**
- Make sure `.env` file is in root directory (same level as `package.json`)
- Restart dev server after changing `.env`
- Variables must start with `VITE_` prefix
- Check for typos in variable names

### Issue: "Authentication errors"

**Solutions:**
- Verify Azure AD values in `.env` are correct
- Check redirect URI matches Azure AD configuration
- Ensure user is added to Azure AD groups
- Check browser console for specific error messages

### Issue: "CORS errors in console"

**Note:** Some endpoints may show CORS errors. These are handled gracefully:
- FAQ questions endpoint should work (CORS fixed)
- Other endpoints may show CORS errors but won't break the app
- Backend team needs to fix CORS for all endpoints (see API_SPECIFICATION.md)

### Issue: "No roles showing in role selection"

**Solutions:**
- Check that Azure AD group IDs are configured in `.env`
- Verify user is a member of the Azure AD groups
- If no groups configured, all roles will show (for testing)
- Check browser console for authentication errors

---

## 📚 Key Documentation Files

- **[README.md](./README.md)** - Main documentation
- **[API_SPECIFICATION.md](./API_SPECIFICATION.md)** - Complete API specification for backend team
- **[PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md)** - Project organization
- **[DEPLOY_TO_AMPLIFY.md](./DEPLOY_TO_AMPLIFY.md)** - Deployment guide

---

## 🛠️ Available Commands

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

---

## 📞 Getting Help

If you encounter issues:

1. **Check the documentation:**
   - README.md for general setup
   - API_SPECIFICATION.md for API details
   - Browser console for error messages

2. **Common checks:**
   - Environment variables are set correctly
   - Azure AD is configured properly
   - Backend API is accessible
   - User has proper permissions

3. **For backend issues:**
   - See API_SPECIFICATION.md for endpoint requirements
   - Check CORS configuration
   - Verify authentication tokens

---

## ✅ Setup Verification Checklist

Before starting development, verify:

- [ ] Application starts without errors (`npm run dev`)
- [ ] Login page appears
- [ ] Can log in with Azure AD
- [ ] Role selection screen appears
- [ ] Can select a role and see dashboard
- [ ] FAQ questions load in sidebar
- [ ] Can execute a query successfully
- [ ] No critical errors in browser console

---

**You're all set!** 🎉

If all checks pass, you're ready to start developing. Refer to the documentation files for more details on specific features and APIs.

