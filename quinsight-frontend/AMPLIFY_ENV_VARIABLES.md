# Amplify Environment Variables - Required Configuration

## ✅ Currently Set (From Your Screenshot)

You have these environment variables configured in Amplify:

1. **VITE_API_BASE_URL** ✅
   - Value: `https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod`
   - Used for: FAQ questions, session metrics, system health

2. **VITE_BEDROCK_AGENTCORE_ENDPOINT** ✅
   - Value: `https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT`
   - Used for: Executing queries via Bedrock AgentCore

---

## ❌ Missing Environment Variables

### Critical Issues:

1. **No Authentication Method Configured**
   - Bedrock AgentCore requires AWS SigV4 authentication
   - Your code currently has no way to authenticate

2. **Missing Proxy Configuration** (If using proxy approach)
   - `VITE_USE_PROXY` - Not set
   - `VITE_PROXY_URL` - Not set

3. **Missing AWS Credentials** (If using direct SigV4 - NOT RECOMMENDED)
   - `VITE_AWS_ACCESS_KEY_ID` - Not set
   - `VITE_AWS_SECRET_ACCESS_KEY` - Not set
   - `VITE_AWS_SESSION_TOKEN` - Not set (optional)

---

## 🔧 Recommended Solution: Use Backend Proxy

### Step 1: Deploy Backend Proxy

You have a Python proxy server (`python-proxy-server.py`). Deploy it as:
- Lambda function + API Gateway, OR
- ECS service, OR  
- EC2 instance

### Step 2: Add Environment Variables

In Amplify Console → Environment Variables, add:

```env
VITE_USE_PROXY=true
VITE_PROXY_URL=https://your-proxy-api.execute-api.us-west-2.amazonaws.com/prod
```

**Replace `your-proxy-api.execute-api.us-west-2.amazonaws.com/prod` with your actual proxy URL.**

### Step 3: Redeploy

After adding variables, trigger a new deployment.

---

## 🚫 Alternative (NOT RECOMMENDED): Direct SigV4

If you must use direct SigV4 authentication (NOT secure for production):

```env
VITE_AWS_ACCESS_KEY_ID=AKIA...
VITE_AWS_SECRET_ACCESS_KEY=wJalr...
VITE_AWS_SESSION_TOKEN=IQoJb...  # Optional, for temporary credentials
```

**⚠️ WARNING:** These credentials will be visible in the browser's source code. Anyone can see and use them. This is a security risk.

---

## 🔍 How to Check What's Happening

1. **Open your deployed app** in browser
2. **Open Developer Tools** (F12)
3. **Go to Console tab**
4. **Look for**:
   - "API Configuration:" log - Shows what the app is using
   - Error messages - Will tell you exactly what's missing
   - Network tab - Shows failed API calls

---

## 📋 Complete Environment Variables List

### Minimum Required (for proxy approach):
```env
VITE_API_BASE_URL=https://ohpke1zorh.execute-api.us-west-2.amazonaws.com/prod
VITE_BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT
VITE_USE_PROXY=true
VITE_PROXY_URL=https://your-proxy-url-here.com
```

### All Optional (if needed):
```env
# Only if not using proxy
VITE_AWS_ACCESS_KEY_ID=...
VITE_AWS_SECRET_ACCESS_KEY=...
VITE_AWS_SESSION_TOKEN=...
```

---

## 🎯 Quick Action Items

1. ✅ Verify current variables are correct
2. ❌ **Add `VITE_USE_PROXY=true`**
3. ❌ **Add `VITE_PROXY_URL=<your-proxy-url>`**
4. ❌ **Deploy your Python proxy server** (if not already deployed)
5. ❌ **Configure CORS** on your API Gateway
6. ✅ Redeploy Amplify app after adding variables

---

## 📞 Need Help?

Check the browser console for specific error messages and share them. Common errors:

- "AWS credentials not found" → Need proxy or credentials
- CORS error → Configure CORS on API Gateway  
- 403 Forbidden → Authentication failed
- Network error → API not reachable

