import { useState, useEffect } from 'react';
import { Card, CardContent, CardTitle, CardDescription } from './ui/card';
import { CheckCircle, Shield, AlertCircle, Loader2, CreditCard, Coins } from 'lucide-react';
import { getUserGroups } from '../services/auth';
import { getAvailableRoles, type ApplicationRole } from '../config/roles';
import { cn } from './ui/utils';

// Get icon for each role
const getRoleIcon = (roleId: string) => {
  switch (roleId) {
    case 'personal_loans':
      return Coins; // Coins icon for Personal Loans
    case 'credit':
      return CreditCard; // Credit Card icon for Credit
    default:
      return Shield; // Default shield icon
  }
};

interface RoleSelectionProps {
  onRoleSelected: (role: ApplicationRole) => void;
  userName?: string;
  userEmail?: string;
}

export function RoleSelection({ onRoleSelected, userName, userEmail }: RoleSelectionProps) {
  const [availableRoles, setAvailableRoles] = useState<ApplicationRole[]>([]);
  const [selectedRole, setSelectedRole] = useState<ApplicationRole | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    try {
      // Get user's Azure AD groups
      const userGroups = getUserGroups();
      console.log('User groups from token:', userGroups);
      
      // Filter to get available roles
      const roles = getAvailableRoles(userGroups);
      console.log('Available roles for user:', roles);
      
      if (roles.length === 0) {
        setError('No roles available. You may not have access to any application roles.');
      } else {
        setAvailableRoles(roles);
        // If only one role, auto-select it (but don't auto-continue - let user see it)
        if (roles.length === 1) {
          setSelectedRole(roles[0]);
        }
      }
      
      setIsLoading(false);
    } catch (err) {
      console.error('Error loading roles:', err);
      setError('Failed to load available roles. Please refresh the page.');
      setIsLoading(false);
    }
  }, []);

  const handleSelectRole = (role: ApplicationRole) => {
    setSelectedRole(role);
    
    // Auto-continue after a brief delay for visual feedback
    setTimeout(() => {
      onRoleSelected(role);
    }, 300); // 300ms delay to show selection animation
  };

  if (isLoading) {
    return (
      <div className="h-screen w-screen bg-background dark flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading available roles...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="h-screen w-screen bg-background dark flex items-center justify-center">
        <Card className="max-w-md w-full mx-4">
          <CardContent className="pt-6">
            <div className="flex flex-col items-center text-center space-y-4">
              <AlertCircle className="h-12 w-12 text-destructive" />
              <CardTitle className="text-2xl">Access Error</CardTitle>
              <CardDescription className="text-base">{error}</CardDescription>
              <p className="text-sm text-muted-foreground">
                Please contact your administrator to grant access to application roles.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (availableRoles.length === 0) {
    return (
      <div className="h-screen w-screen bg-background dark flex items-center justify-center">
        <Card className="max-w-md w-full mx-4">
          <CardContent className="pt-6">
            <div className="flex flex-col items-center text-center space-y-4">
              <Shield className="h-12 w-12 text-muted-foreground" />
              <CardTitle className="text-2xl">No Access</CardTitle>
              <CardDescription className="text-base">
                You don't have access to any application roles.
              </CardDescription>
              <p className="text-sm text-muted-foreground">
                Please contact your administrator to grant access.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="h-screen w-screen bg-background dark flex items-center justify-center p-4">
      <div className="flex flex-col items-center justify-center space-y-8 w-full max-w-5xl animate-in fade-in duration-500">
        {/* Welcome Header */}
        <div className="text-center space-y-3 mb-2">
          <h1 className="text-4xl md:text-5xl font-bold text-foreground tracking-tight">
            Welcome{userName ? `, ${userName}` : ''}!
          </h1>
          {userEmail && (
            <p className="text-muted-foreground text-base md:text-lg">
              {userEmail}
            </p>
          )}
          <p className="text-muted-foreground text-base md:text-lg pt-2">
            Please select a role to continue.
          </p>
        </div>

        {/* Role Selection Cards - Smaller, centered for both single and multiple roles */}
        <div className="w-full flex justify-center">
          <div className={cn(
            availableRoles.length === 1 
              ? "w-full max-w-xs" 
              : "grid grid-cols-1 md:grid-cols-2 gap-6 w-full max-w-lg"
          )}>
            {availableRoles.map((role) => {
              const isSelected = selectedRole?.id === role.id;
              const RoleIcon = getRoleIcon(role.id);
              return (
                <Card
                  key={role.id}
                  className={cn(
                    "cursor-pointer transition-all duration-300 ease-out border-2 relative overflow-hidden group rounded-lg",
                    "hover:scale-[1.03] hover:shadow-2xl active:scale-[0.97]",
                    isSelected
                      ? "border-primary !bg-primary/10 shadow-2xl ring-4 ring-primary/40 scale-[1.03]"
                      : "border-border/50 hover:border-primary/70 hover:!bg-card/90 hover:shadow-xl !bg-card",
                    "w-full"
                  )}
                  onClick={() => handleSelectRole(role)}
                >
                  {/* Subtle gradient overlay */}
                  <div className={cn(
                    "absolute inset-0 bg-gradient-to-br transition-opacity duration-300 pointer-events-none rounded-lg",
                    isSelected 
                      ? "opacity-100 from-primary/5 via-primary/5 to-primary/10" 
                      : "opacity-0 group-hover:opacity-100 from-primary/3 via-primary/2 to-primary/5"
                  )} />
                  
                  <CardContent className="p-4 relative z-10">
                    <div className="flex flex-col items-center text-center space-y-3">
                      <div className={cn(
                        "flex h-12 w-12 items-center justify-center rounded transition-all duration-300 shadow-lg",
                        isSelected
                          ? "bg-primary text-primary-foreground shadow-primary/50 scale-110"
                          : "bg-muted text-muted-foreground group-hover:bg-primary/20 group-hover:text-primary group-hover:scale-105"
                      )}>
                        <RoleIcon className="h-6 w-6" />
                      </div>
                      <div className="space-y-2 w-full">
                        <div className="flex items-center justify-center">
                          <div className="flex items-center gap-2.5">
                            <CardTitle className="text-lg font-bold text-foreground">
                              {role.name}
                            </CardTitle>
                            {isSelected && (
                              <CheckCircle className="h-5 w-5 text-primary shrink-0 animate-in fade-in zoom-in duration-300" />
                            )}
                          </div>
                        </div>
                        <CardDescription className="text-sm leading-relaxed px-2 text-muted-foreground/90">
                          {role.description}
                        </CardDescription>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
