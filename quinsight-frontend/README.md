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
   VITE_API_BASE_URL=https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod
   VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT
   ```

4. **Start development server**
   
   **Option A: Direct (without proxy)**
   ```bash
   npm run dev
   ```
   
   **Option B: With Python Proxy Server (recommended for local development)**
   ```bash
   # Terminal 1: Start Python proxy server
   python python-proxy-server.py
   
   # Terminal 2: Start frontend dev server
   npm run dev
   ```
   
   The Python proxy server will run on `http://localhost:3001` and handle AWS SigV4 authentication.
   
   The app will open at `http://localhost:3000`
   
   **Note:** The Python proxy server handles AWS SigV4 authentication server-side, making local development easier. See [PROXY_SETUP.md](./PROXY_SETUP.md) for details.

## 📦 Available Scripts

```bash
# Development
npm run dev          # Start dev server (port 3000)
npm run proxy        # Start Node.js proxy server (port 3001)
npm run dev:proxy    # Start both dev server and proxy concurrently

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
# API Base URL (for FAQ questions endpoint)
VITE_API_BASE_URL=https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod

# Bedrock AgentCore Runtime Endpoint (for executing queries)
VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT

# AWS Credentials for SigV4 Authentication (temporary - will be handled differently going forward)
# NOTE: Vite requires VITE_ prefix for environment variables to be accessible in browser
VITE_AWS_ACCESS_KEY_ID=your-access-key-id
VITE_AWS_SECRET_ACCESS_KEY=your-secret-access-key
VITE_AWS_SESSION_TOKEN=your-session-token  # Optional, required for temporary credentials
```

**Defaults (if not set in .env):**
- API Base URL: `https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod`
- Bedrock AgentCore: `https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT`

**Note:** The Bedrock AgentCore endpoint requires AWS SigV4 authentication. See Authentication section below.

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
│   │   ├── Sidebar.tsx      # Left sidebar with FAQ/queries
│   │   ├── ResultsStack.tsx # Dashboard results display
│   │   └── ConversationVisualization.tsx  # Chat mode charts
│   ├── services/
│   │   └── api.ts           # API service layer
│   ├── types/
│   │   └── api.ts           # TypeScript types
│   └── App.tsx              # Main application component
├── public/                  # Static assets
├── .env                     # Environment variables (create this)
├── vite.config.ts           # Vite configuration
├── package.json             # Dependencies
└── README.md                # This file
```

## ✨ Features

- **Dashboard Mode**: Tabbed interface with data tables, charts, and insights
- **Conversation Mode**: Chat-like interface for query results
- **FAQ Integration**: Pre-defined queries from backend API
- **Real-time Charts**: Interactive charts using Recharts
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Dark Theme**: Modern dark UI

## 🔌 API Integration

The frontend uses a single API base URL for all endpoints:

**Base URL:** `https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod`

**Endpoints:**
- `GET /questions` - Get FAQ questions list
- `GET /faq/:questionId` - Execute FAQ query by ID

See [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) for complete API specification.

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
- Verify backend API is running
- Check browser console for specific error messages
- **Bedrock AgentCore**: Ensure AWS SigV4 authentication is configured (see Authentication section)

### Authentication (Bedrock AgentCore)
The Bedrock AgentCore endpoint requires AWS SigV4 authentication. Configure authentication via:
- AWS SDK with credentials configured
- Backend proxy that handles SigV4 signing
- API Gateway with IAM authentication

For local development, you may need to configure AWS credentials:
```bash
# Set AWS credentials (if using AWS SDK directly)
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_REGION=us-west-2
```

## 📚 Additional Documentation

- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** - Complete API specification for backend team
- **[PROXY_SETUP.md](./PROXY_SETUP.md)** - Guide for setting up the proxy server for local development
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

