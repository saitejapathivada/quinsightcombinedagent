import { Badge } from "./ui/badge";
import { Switch } from "./ui/switch";
import { BarChart3, MessageSquare } from "lucide-react";

export interface HeaderProps {
  role: string;
  viewMode?: 'dashboard' | 'conversation';
  onViewModeChange?: (mode: 'dashboard' | 'conversation') => void;
}

export function Header({ role, viewMode = 'dashboard', onViewModeChange }: HeaderProps) {
  return (
    <>
      <header className="border-b border-border/50 bg-background/95 backdrop-blur-sm supports-[backdrop-filter]:bg-background/60">
        <div className="flex h-14 items-center justify-between px-6">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
                <span className="text-primary-foreground text-sm font-medium">Q</span>
              </div>
              <div>
                <h1 className="text-base font-medium text-foreground">Quinsight</h1>
                <p className="text-xs text-muted-foreground">Analytics Platform</p>
              </div>
            </div>
            
            {/* View Mode Toggle - Integrated into Header */}
            {onViewModeChange && (
              <div className="flex items-center gap-3 ml-8">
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
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10">
              <span className="text-xs font-medium text-primary">ZJB</span>
            </div>
          </div>
        </div>
      </header>
    </>
  );
}