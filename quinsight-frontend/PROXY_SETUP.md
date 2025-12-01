# Proxy Server Setup Guide

## Overview

A simple Node.js proxy server handles AWS SigV4 signing on the backend, allowing the frontend to test response handling without dealing with SigV4 complexity.

## Why Use the Proxy?

1. **Simpler**: No SigV4 signing in the browser
2. **More Secure**: AWS credentials stay on the server
3. **Easier to Test**: Focus on response handling, not authentication
4. **Future-Ready**: Easy to switch to bearer token authentication later

## Setup

### 1. Install Dependencies

```bash
npm install express cors
```

### 2. Configure Environment Variables

Create a `.env` file (for the proxy server) or set environment variables:

```bash
# Proxy Server Port (optional, defaults to 3001)
PROXY_PORT=3001

# AWS Region
AWS_REGION=us-west-2

# Bedrock AgentCore Endpoint
BEDROCK_AGENTCORE_ENDPOINT=https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT

# AWS Credentials (for proxy server)
AWS_ACCESS_KEY_ID=your-access-key-id
AWS_SECRET_ACCESS_KEY=your-secret-access-key
AWS_SESSION_TOKEN=your-session-token  # Optional, for temporary credentials
```

### 3. Start the Proxy Server

```bash
# Start proxy server only
npm run proxy

# OR start both frontend and proxy together
npm run dev:proxy
```

The proxy server will start on `http://localhost:3001` (or your configured port).

### 4. Configure Frontend to Use Proxy

Update your `.env` file (frontend):

```bash
# Enable proxy
VITE_USE_PROXY=true
VITE_PROXY_URL=http://localhost:3001
```

Or set these when starting the dev server:

```bash
VITE_USE_PROXY=true VITE_PROXY_URL=http://localhost:3001 npm run dev
```

### 5. Restart Frontend Dev Server

After updating environment variables, restart your frontend dev server:

```bash
npm run dev
```

## How It Works

1. **Frontend** sends request to proxy: `POST http://localhost:3001/api/bedrock/invoke`
2. **Proxy** signs the request with AWS SigV4
3. **Proxy** forwards the signed request to Bedrock AgentCore
4. **Proxy** streams the response back to frontend
5. **Frontend** receives and handles the response normally

## Request Format

The proxy expects the same request body format as Bedrock AgentCore:

```json
{
  "question_id": "faq_001",  // or null
  "question": null,          // or "your question"
  "session_id": "session-xxx-xxx-xxx"
}
```

## Response Format

The proxy streams responses exactly as received from Bedrock AgentCore (SSE format).

## Testing

1. Start the proxy server: `npm run proxy`
2. Start the frontend: `npm run dev`
3. Make requests from the frontend - they'll go through the proxy automatically

## Switching to Bearer Token (Future)

When bearer token authentication is implemented:

1. Update the proxy to use bearer token instead of SigV4
2. Frontend code remains the same - just update the proxy implementation
3. Easy migration path!

## Troubleshooting

### Proxy Server Not Starting

- Check if port 3001 is already in use
- Verify AWS credentials are set correctly
- Check console for error messages

### Frontend Can't Connect to Proxy

- Verify proxy is running: `curl http://localhost:3001/health`
- Check `VITE_PROXY_URL` matches the proxy server URL
- Ensure `VITE_USE_PROXY=true` is set

### CORS Errors

- Proxy already includes CORS middleware
- Verify your frontend origin is in the CORS allowed origins list

