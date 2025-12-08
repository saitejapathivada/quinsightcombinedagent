import { Button } from "./ui/button";
import { LogIn } from "lucide-react";
import { login } from "../services/auth";

interface LoginProps {
  onLogin?: () => void;
}

export function Login({ onLogin }: LoginProps) {
  // TODO: Replace with actual logo path
  const logoImage = '/vite.svg'; // Placeholder - replace with your logo

  const handleLogin = async () => {
    try {
      // Redirect to Azure AD login
      await login();
      // Note: login() will redirect, so onLogin won't be called
      // But we keep it for fallback/error handling
    } catch (error) {
      console.error('Azure AD login error:', error);
      // Fallback: if Azure AD is not configured, use local auth
      if (onLogin) {
        onLogin();
      }
    }
  };

  return (
    <div className="h-screen w-screen bg-background dark flex items-center justify-center">
      <div className="flex flex-col items-center justify-center space-y-8 px-6">
        {/* Logo */}
        <div className="flex items-center justify-center mb-4">
          <img 
            src={logoImage} 
            alt="Quinsight Logo" 
            className="h-16 w-16 object-contain"
            onError={(e) => {
              // Fallback if logo not found
              (e.target as HTMLImageElement).style.display = 'none';
            }}
          />
        </div>

        {/* Login Card */}
        <div className="bg-card border border-border rounded-lg shadow-lg p-8 w-full max-w-md">
          <div className="flex flex-col items-center space-y-6">
            {/* Welcome Text */}
            <div className="text-center space-y-2 pt-6">
              <h1 className="text-2xl font-semibold text-foreground">
                Quinsight
              </h1>
              <p className="text-sm text-muted-foreground">
                Smarter Insights | Better Decisions
              </p>
            </div>

            {/* Login Button */}
            <Button
              onClick={handleLogin}
              size="lg"
              className="w-full h-12 text-base font-medium"
            >
              <LogIn className="w-5 h-5 mr-2" />
              Sign in
            </Button>
          </div>
        </div>

        {/* Footer Text */}
        <p className="text-xs text-muted-foreground/60 text-center max-w-md">
          By signing in, you agree to access the Quinsight Analytics Platform
        </p>
      </div>
    </div>
  );
}

