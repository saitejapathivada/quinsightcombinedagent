import { Badge } from "./ui/badge";
import { Switch } from "./ui/switch";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";
import { BarChart3, MessageSquare, LogOut } from "lucide-react";

export interface HeaderProps {
  role: string;
  viewMode?: 'dashboard' | 'conversation';
  onViewModeChange?: (mode: 'dashboard' | 'conversation') => void;
  onSignOut?: () => void;
  onLogoClick?: () => void;
  userInitials?: string;
  isModeSwitchDisabled?: boolean; // Disable mode switch when request is processing
}

export function Header({ role, viewMode = 'dashboard', onViewModeChange, onSignOut, onLogoClick, userInitials = 'ZJB', isModeSwitchDisabled = false }: HeaderProps) {
  return (
    <>
      <header className="border-b border-border/50 bg-background/95 backdrop-blur-sm supports-[backdrop-filter]:bg-background/60">
        <div className="flex h-14 items-center justify-between px-6">
          <div className="flex items-center gap-4">
            <button
              onClick={() => {
                if (onLogoClick) {
                  onLogoClick();
                } else if (onViewModeChange) {
                  onViewModeChange('dashboard');
                }
              }}
              className="flex items-center gap-3 cursor-pointer hover:opacity-80 transition-opacity outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background rounded-md"
              aria-label="Go to Dashboard"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
                <span className="text-primary-foreground text-sm font-medium">Q</span>
              </div>
              <div>
                <h1 className="text-base font-medium text-foreground">Quinsight</h1>
                <p className="text-xs text-muted-foreground">Analytics Platform</p>
              </div>
            </button>
            
            {/* View Mode Toggle - Integrated into Header */}
            {onViewModeChange && (
              <div className={`flex items-center gap-3 ml-8 ${isModeSwitchDisabled ? 'opacity-50 pointer-events-none' : ''}`}>
                <div className="flex items-center gap-2 bg-card/50 p-1 rounded-lg border border-border/30">
                  <div className={`flex items-center gap-2 px-2 py-1 rounded-md transition-all duration-200 ${
                    viewMode === 'dashboard'
                      ? 'bg-primary text-primary-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}>
                    <BarChart3 className="w-3 h-3" />
                    <span className="text-xs font-medium">Dashboard</span>
                  </div>

                  <Switch
                    checked={viewMode === 'conversation'}
                    onCheckedChange={(checked) => onViewModeChange(checked ? 'conversation' : 'dashboard')}
                    className="data-[state=checked]:bg-primary scale-75"
                    disabled={isModeSwitchDisabled}
                  />

                  <div className={`flex items-center gap-2 px-2 py-1 rounded-md transition-all duration-200 ${
                    viewMode === 'conversation'
                      ? 'bg-primary text-primary-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}>
                    <MessageSquare className="w-3 h-3" />
                    <span className="text-xs font-medium">Conversation</span>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-4">
            <Badge variant="secondary" className="text-xs">
              {role}
            </Badge>
            
            {/* User Avatar with Dropdown Menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 hover:bg-primary/20 transition-colors cursor-pointer outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background">
                  <span className="text-xs font-medium text-primary">{userInitials}</span>
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent 
                align="end" 
                className="w-48 !bg-[#1C2333] !border !border-[#2B354A] shadow-lg [&_*]:!text-white [&_p]:!text-white"
                style={{ 
                  backgroundColor: '#1C2333', 
                  borderColor: '#2B354A',
                  borderWidth: '1px',
                  color: '#E5E7EB'
                }}
              >
                <DropdownMenuLabel 
                  style={{ color: '#E5E7EB' }} 
                  className="!text-[#E5E7EB] [&_*]:!text-[#E5E7EB]"
                >
                  <div className="flex flex-col space-y-1" style={{ color: '#E5E7EB' }}>
                    <p 
                      className="text-sm leading-none !text-white" 
                      style={{ color: '#E5E7EB', fontWeight: 600 }}
                    >
                      User Details
                    </p>
                    <p 
                      className="text-xs leading-none !text-white" 
                      style={{ color: '#E5E7EB', fontWeight: 400 }}
                    >
                      {userInitials}
                    </p>
            </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator className="!bg-[#2B354A]" style={{ backgroundColor: '#2B354A' }} />
                <DropdownMenuItem 
                  className="cursor-pointer !text-[#A7B1C2] hover:!bg-[#2B354A] hover:!text-[#E5E7EB] focus:!bg-[#2B354A] [&_svg]:!text-[#A7B1C2]"
                  onClick={onSignOut}
                >
                  <LogOut className="mr-2 h-4 w-4" />
                  <span>Sign Out</span>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>
    </>
  );
}