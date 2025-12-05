# Amplify Deployment - API Troubleshooting Guide

## 🔍 Current Issues

Based on your deployment and the "Waiting for API response..." messages, here are the identified problems:

### 1. **Missing AWS Credentials for Bedrock AgentCore**
The Bedrock AgentCore API requires AWS SigV4 authentication. Your frontend code is trying to sign requests but doesn't have credentials configured.

**Current Environment Variables:**
- ✅ `VITE_API_BASE_URL` - Set correctly
- ✅ `VITE_BEDROCK_AGENTCORE_ENDPOINT` - Set correctly
- ❌ AWS Credentials - **MISSING**

### 2. **No Proxy Server**
The code can use a proxy to handle SigV4 signing server-side, but:
- ❌ `VITE_USE_PROXY` - Not set
- ❌ `VITE_PROXY_URL` - Not set
- ❌ No backend proxy deployed (the Python proxy runs locally only)

### 3. **CORS Issues**
Your APIs in a different AWS account might not have CORS configured to allow requests from Amplify domains.

---

## ✅ Required Environment Variables

Add these to Amplify Console → Environment Variables:

### Option A: Use Backend Proxy (Recommended)

```env
VITE_API_BASE_URL=https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod
VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT
VITE_USE_PROXY=true
VITE_PROXY_URL=https://your-backend-proxy-url.com
```

**Note:** You need to deploy a backend proxy server that handles SigV4 signing.

### Option B: Direct SigV4 (Not Recommended - Security Risk)

```env
VITE_API_BASE_URL=https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod
VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT
VITE_AWS_ACCESS_KEY_ID=your-access-key
VITE_AWS_SECRET_ACCESS_KEY=your-secret-key
VITE_AWS_SESSION_TOKEN=your-session-token  # Optional, for temporary credentials
```

**⚠️ WARNING:** Exposing AWS credentials in frontend code is a **security risk**. They will be visible in the browser's source code.

---

## 🔧 Solutions

### Solution 1: Deploy Backend Proxy (RECOMMENDED)

Deploy your Python proxy server as a backend service that handles SigV4 signing:

1. **Deploy proxy server** (Lambda + API Gateway, ECS, or EC2)
2. **Get proxy URL** (e.g., `https://your-proxy-api.execute-api.us-west-2.amazonaws.com/prod`)
3. **Add environment variables in Amplify:**
   ```
   VITE_USE_PROXY=true
   VITE_PROXY_URL=https://your-proxy-api.execute-api.us-west-2.amazonaws.com/prod
   ```

### Solution 2: Configure CORS on API Gateway

Ensure your API Gateway allows requests from Amplify domains:

**CORS Configuration:**
```json
{
  "Access-Control-Allow-Origin": "https://*.amplifyapp.com",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Amzn-Bedrock-AgentCore-Runtime-Session-Id"
}
```

Or allow all origins (for development):
```json
{
  "Access-Control-Allow-Origin": "*"
}
```

### Solution 3: Use API Gateway with IAM Authorization

Instead of direct Bedrock AgentCore calls, create API Gateway endpoints that:
1. Handle SigV4 authentication using IAM role
2. Forward requests to Bedrock AgentCore
3. Return responses to frontend

This way, the frontend only needs to call API Gateway (which handles auth).

---

## 🔍 API Endpoints Being Called

Your frontend calls these endpoints:

1. **FAQ Questions**: `GET {VITE_API_BASE_URL}/questions`
   - Should return: `{ queries: [{ id: "faq_001", question: "..." }] }`
   - This uses `VITE_API_BASE_URL` ✅

2. **Execute Query**: `POST {VITE_BEDROCK_AGENTCORE_ENDPOINT}`
   - Requires: AWS SigV4 authentication ❌
   - This is where authentication fails

3. **Session Metrics**: `GET {VITE_API_BASE_URL}/session/metrics/{sessionId}`
   - Should return session metrics
   - Uses `VITE_API_BASE_URL` ✅

4. **System Health**: `GET {VITE_API_BASE_URL}/health`
   - Should return health status
   - Uses `VITE_API_BASE_URL` ✅

---

## 🐛 Debugging Steps

### Step 1: Check Browser Console

Open your deployed Amplify app and check the browser console (F12):

1. Look for **API Configuration** logs:
   ```javascript
   API Configuration: {
     API_BASE_URL: "...",
     BEDROCK_AGENTCORE_ENDPOINT: "...",
     USE_PROXY: false,  // ← Should be true if using proxy
     ...
   }
   ```

2. Look for **error messages**:
   - "AWS credentials not found" → Missing credentials
   - CORS errors → CORS not configured
   - 403 Forbidden → Authentication failed
   - Network errors → API not reachable

### Step 2: Verify Environment Variables

In Amplify Console:
1. Go to: **App settings** → **Environment variables**
2. Verify all required variables are set
3. Check for typos or extra spaces
4. **Redeploy** after adding/modifying variables

### Step 3: Test API Endpoints Directly

Use curl or Postman to test:

```bash
# Test FAQ Questions API
curl https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod/questions

# Check CORS headers
curl -I -X OPTIONS https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod/questions \
  -H "Origin: https://your-app.amplifyapp.com"
```

---

## 📋 Quick Fix Checklist

- [ ] Add `VITE_USE_PROXY=true` and `VITE_PROXY_URL` if using proxy
- [ ] OR add AWS credentials if using direct SigV4 (not recommended)
- [ ] Configure CORS on API Gateway to allow Amplify domains
- [ ] Verify all environment variables are set in Amplify Console
- [ ] Redeploy after adding environment variables
- [ ] Check browser console for specific error messages
- [ ] Test API endpoints directly to verify they're accessible

---

## 🚀 Recommended Architecture

```
Frontend (Amplify)
    ↓ HTTPS
API Gateway (with CORS enabled)
    ↓ SigV4 Auth (using IAM role)
Lambda Function
    ↓ SigV4 Auth
Bedrock AgentCore
```

This way:
- ✅ Frontend doesn't need AWS credentials
- ✅ Authentication handled by API Gateway + Lambda
- ✅ CORS configured on API Gateway
- ✅ Secure and scalable

---

## 📞 Next Steps

1. **Immediate**: Check browser console for specific errors
2. **Short-term**: Deploy a backend proxy or API Gateway endpoint
3. **Long-term**: Implement proper IAM-based authentication

Share the browser console errors and we can provide more specific fixes!

