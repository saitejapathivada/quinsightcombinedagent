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
   Create a `.env` file in the root directory:
   ```env
   VITE_API_BASE_URL=https://qcc592cje7.execute-api.us-west-2.amazonaws.com/dev
   VITE_FAQ_EXECUTION_BASE_URL=https://dcur9wcql4.execute-api.us-west-2.amazonaws.com/dev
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
# Main API Base URL (required for query execution)
VITE_API_BASE_URL=https://qcc592cje7.execute-api.us-west-2.amazonaws.com/dev

# FAQ Execution API URL (optional, defaults to VITE_API_BASE_URL)
VITE_FAQ_EXECUTION_BASE_URL=https://your-api-gateway-url.execute-api.us-west-2.amazonaws.com/dev
```

**For Production:**
```env
VITE_API_BASE_URL=
VITE_FAQ_EXECUTION_BASE_URL=
```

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

The frontend expects a backend API with the following endpoints: Subjective to change

- `GET /api/queries/faq` - Get FAQ questions
- `GET /faq/:questionId` - Execute FAQ query
- `POST /api/query/execute` - Execute natural language query
- `GET /api/system/metrics` - Get system health metrics
- `POST /api/session/create` - Create session
- `GET /api/session/metrics/:sessionId` - Get session metrics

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
- Check that `VITE_API_BASE_URL` is correct in `.env`
- Verify backend API is running
- Check browser console for specific error messages

## 📚 Additional Documentation

- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** - Complete API specification for backend team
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

