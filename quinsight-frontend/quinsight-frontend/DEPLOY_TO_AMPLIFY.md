# 🚀 Deploy to AWS Amplify - Step by Step Guide

This guide will help you deploy the Quinsight Frontend to AWS Amplify.

---

## 📋 Prerequisites

1. ✅ AWS Account (free tier is fine)
2. ✅ GitHub repository connected (already done: `https://github.com/harsha-perla/quinsight-frontend`)
3. ✅ Code is ready to deploy
4. ✅ `amplify.yml` is configured (already done)

---

## 🎯 Method 1: AWS Amplify Console (Recommended - Easiest)

### Step 1: Commit and Push Your Code

First, make sure all changes are committed and pushed to GitHub:

```bash
# Navigate to project directory
cd quinsight-frontend

# Add all changes
git add .

# Commit changes
git commit -m "Configure Vite cache directory"

# Push to GitHub
git push origin main
```

### Step 2: Connect Repository to AWS Amplify

1. **Go to AWS Amplify Console**
   - Visit: https://console.aws.amazon.com/amplify/
   - Sign in to your AWS account

2. **Create New App**
   - Click **"New app"** → **"Host web app"**
   - Select **"GitHub"** as your repository service
   - Click **"Continue"**

3. **Authorize GitHub**
   - Click **"Authorize Amplify"** if you haven't already
   - Grant permissions to access your repositories
   - Select repository: **`harsha-perla/quinsight-frontend`**
   - Select branch: **`main`**
   - Click **"Next"**

4. **Configure Build Settings**
   - Amplify will automatically detect the `amplify.yml` file
   - Verify the settings:
     ```
     version: 1
     frontend:
       phases:
         preBuild:
           commands:
             - npm ci
         build:
           commands:
             - npm run build
       artifacts:
         baseDirectory: build
         files:
           - '**/*'
     ```
   - Click **"Next"**

5. **Review and Deploy**
   - Review all settings
   - Click **"Save and deploy"**

### Step 3: Wait for Deployment

- Amplify will:
  1. Clone your repository
  2. Install dependencies (`npm ci`)
  3. Build your app (`npm run build`)
  4. Deploy to a CloudFront CDN
  5. Provide you with a live URL (e.g., `https://main.xxxxx.amplifyapp.com`)

### Step 4: Access Your App

- Once deployment completes, you'll see a green checkmark
- Click on the deployment to see the live URL
- Your app will be accessible at: `https://main.xxxxx.amplifyapp.com`

---

## 🔄 Automatic Deployments

After the initial setup:
- ✅ **Every push to `main` branch** will automatically trigger a new deployment
- ✅ Amplify will build and deploy automatically
- ✅ You'll get email notifications for deployment status
- ✅ You can view deployment logs in the Amplify Console

---

## 🔧 Method 2: AWS Amplify CLI (Advanced)

If you prefer using the CLI:

### Step 1: Install Amplify CLI

```bash
npm install -g @aws-amplify/cli
```

### Step 2: Configure Amplify

```bash
amplify configure
```

### Step 3: Initialize Amplify

```bash
cd quinsight-frontend
amplify init
```

### Step 4: Add Hosting

```bash
amplify add hosting
```

### Step 5: Publish

```bash
amplify publish
```

---

## 📝 Environment Variables (If Needed)

If your app needs environment variables:

1. Go to **Amplify Console** → Your App → **Environment variables**
2. Add variables with `VITE_` prefix:
   - `VITE_API_URL` = `your-api-url`
   - `VITE_APP_NAME` = `Quinsight`
Add all env ariable from env example
3. Redeploy after adding variables

---

## 🐛 Troubleshooting

### Build Fails

1. **Check Build Logs**
   - Go to Amplify Console → Your App → Build history
   - Click on failed build to see logs

2. **Common Issues**:
   - **Node version**: Make sure Node.js 18+ is used (check `amplify.yml`)
   - **Missing dependencies**: Verify `package.json` is correct
   - **Build errors**: Check TypeScript errors locally first

### Update Build Settings

If you need to customize build:

1. Go to **Amplify Console** → Your App → **Build settings**
2. Edit `amplify.yml` or use the console editor
3. Save and redeploy

### Clear Cache

If builds are failing due to cache:

1. Go to **Amplify Console** → Your App → **Build settings**
2. Click **"Clear cache"**
3. Redeploy

---

## ✅ Verify Deployment

After deployment:

1. ✅ Check the live URL works
2. ✅ Test all features
3. ✅ Check browser console for errors
4. ✅ Verify API connections (if any)

---

## 🎉 Success!

Your app is now live on AWS Amplify! 

- **URL**: Check Amplify Console for your app URL
- **Auto-deploy**: Enabled on every push to `main`
- **HTTPS**: Automatically configured
- **CDN**: CloudFront CDN for fast global access

---

## 📚 Additional Resources

- [AWS Amplify Documentation](https://docs.amplify.aws/)
- [Amplify Console Guide](https://docs.aws.amazon.com/amplify/latest/userguide/welcome.html)
- [Vite Deployment Guide](https://vitejs.dev/guide/static-deploy.html)

---

## 🔐 Custom Domain (Optional)

To add a custom domain:

1. Go to **Amplify Console** → Your App → **Domain management**
2. Click **"Add domain"**
3. Enter your domain name
4. Follow DNS configuration instructions
5. SSL certificate is automatically provisioned

---

**Last Updated**: January 2025
**Status**: Ready to Deploy 🚀

