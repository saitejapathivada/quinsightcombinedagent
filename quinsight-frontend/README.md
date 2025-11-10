# 🚀 Quinsight Frontend - Production Setup

A production-ready React-based analytics workspace application built with TypeScript, Vite, and Tailwind CSS, configured for AWS Amplify deployment.

---

## 🎯 Quick Start

### **NEW TO THIS PROJECT?** 
**👉 Start here: [WHAT_TO_DO_NEXT.md](./WHAT_TO_DO_NEXT.md)** - Simple step-by-step guide for beginners!

### For First-Time Setup:
1. **👉 START HERE**: Read [WHAT_TO_DO_NEXT.md](./WHAT_TO_DO_NEXT.md) - Simple step-by-step guide
2. **⚡ Super Simple**: [SIMPLE_GUIDE.md](./SIMPLE_GUIDE.md) - Just 3 steps to get started!
3. **📖 Full Guide**: [docs/START_HERE.md](./docs/START_HERE.md) - Complete documentation
4. **☁️ Deploy**: See deployment guides when ready

---

## 📁 Project Structure

```
Quinsight_frontend/
├── docs/                   # Documentation
│   ├── START_HERE.md
│   ├── QUICK_START.md
│   ├── SETUP_GUIDE.md
│   ├── PREREQUISITES.md
│   └── STEP_BY_STEP_SUMMARY.md
├── src/                    # Source code (to be migrated from Figma code)
├── public/                 # Static assets
├── amplify.yml             # AWS Amplify configuration
├── vite.config.ts          # Vite configuration
├── package.json            # Dependencies
├── tsconfig.json           # TypeScript configuration
├── tailwind.config.js      # Tailwind CSS configuration
└── .gitignore             # Git ignore rules
```

**Note**: The `Quinsight PL/` folder contains the original Figma code and will be migrated to the production structure.

---

## 🛠️ Tech Stack

- **Framework**: React 18.3.1 with TypeScript
- **Build Tool**: Vite 6.3.5
- **Styling**: Tailwind CSS v4
- **UI Components**: Radix UI + shadcn/ui
- **Charts**: Recharts
- **Icons**: Lucide React
- **Hosting**: AWS Amplify (configured)

---

## 🚀 Quick Commands

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Run linting
npm run lint

# Run type checking
npm run type-check
```

---

## 📚 Documentation

All documentation is in the `docs/` folder:

- **[START_HERE.md](./docs/START_HERE.md)** - Complete getting started guide
- **[QUICK_START.md](./docs/QUICK_START.md)** - Get running in 5 minutes
- **[SETUP_GUIDE.md](./docs/SETUP_GUIDE.md)** - AWS Amplify deployment guide
- **[PREREQUISITES.md](./docs/PREREQUISITES.md)** - System requirements
- **[STEP_BY_STEP_SUMMARY.md](./docs/STEP_BY_STEP_SUMMARY.md)** - Development roadmap

---

## 🎯 Features

- **Dashboard View**: Interactive analytics dashboard
- **Conversation Mode**: Chat-like interface for queries
- **Query Execution**: Step-by-step query processing visualization
- **Data Visualization**: Charts and graphs for data insights
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Dark Theme**: Beautiful dark theme UI

---

## ☁️ Deployment

### AWS Amplify (Recommended)
1. Follow the [SETUP_GUIDE.md](./docs/SETUP_GUIDE.md)
2. Connect your Git repository
3. Deploy automatically on push

### Manual Deployment
1. Build the project: `npm run build`
2. Deploy the `build/` folder to any static hosting service

---

## 🔧 Development

### Prerequisites
- Node.js 18.x or higher
- npm 9.x or higher
- AWS Account (for deployment)

See [PREREQUISITES.md](./docs/PREREQUISITES.md) for detailed requirements.

### Environment Variables
Create a `.env` file for local development:
```env
VITE_API_URL=your-api-url
VITE_APP_NAME=Quinsight
```

**Note**: Vite requires the `VITE_` prefix for environment variables.

---

## 🐛 Troubleshooting

### Common Issues:
1. **Port already in use**: Change port in `vite.config.ts` or use `--port` flag
2. **Build errors**: Check Node.js version (should be 18+)
3. **Missing dependencies**: Delete `node_modules` and run `npm install` again

For more help, see the [SETUP_GUIDE.md](./docs/SETUP_GUIDE.md) troubleshooting section.

---

## 📝 Migration from Figma Code

The code in `Quinsight PL/` folder needs to be migrated to the production structure:

1. Copy `src/` folder from `Quinsight PL/` to root `src/`
2. Copy `public/` folder (if exists) to root `public/`
3. Update imports if needed
4. Test the application
5. Remove `Quinsight PL/` folder after migration

---

## 🎓 Learning Resources

- [React Documentation](https://react.dev/)
- [Vite Documentation](https://vitejs.dev/)
- [Tailwind CSS Documentation](https://tailwindcss.com/)
- [AWS Amplify Documentation](https://docs.amplify.aws/)

---

## 📄 License

This project is a production setup for Quinsight analytics workspace. Please refer to the original design for licensing information.

---

## 🆘 Support

- Check documentation in the `docs/` folder
- Review [SETUP_GUIDE.md](./docs/SETUP_GUIDE.md) for detailed instructions
- Check [PREREQUISITES.md](./docs/PREREQUISITES.md) for system requirements

---

**Last Updated**: January 2025
**Status**: Production Ready 🚀

