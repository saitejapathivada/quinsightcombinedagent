import { useState } from "react";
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
import { BarChart3, MessageSquare, LogOut, Trash2, ListOrdered } from "lucide-react";

export interface HeaderProps {
  role: string;
  viewMode?: 'dashboard' | 'conversation';
  onViewModeChange?: (mode: 'dashboard' | 'conversation') => void;
  onSignOut?: () => void;
  onLogoClick?: () => void;
  userInitials?: string;
  isModeSwitchDisabled?: boolean; // Disable mode switch when request is processing
  queuedQuestions?: string[]; // Questions waiting in queue
  onCancelQueuedQuestion?: (index: number) => void; // Cancel a specific queued question
}

export function Header({ role, viewMode = 'dashboard', onViewModeChange, onSignOut, onLogoClick, userInitials = 'ZJB', isModeSwitchDisabled = false, queuedQuestions = [], onCancelQueuedQuestion }: HeaderProps) {
  const [isQueueOpen, setIsQueueOpen] = useState(false);
  const hasQueuedQuestions = queuedQuestions.length > 0;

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
              <div className="flex items-center gap-3 ml-8">
                <div className={`flex items-center gap-2 bg-card/50 p-1 rounded-lg border border-border/30 ${isModeSwitchDisabled ? 'opacity-50 pointer-events-none' : ''}`}>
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

                {/* Queue Indicator - always visible */}
                <DropdownMenu open={isQueueOpen} onOpenChange={setIsQueueOpen}>
                  <DropdownMenuTrigger asChild>
                    <button className="flex items-center gap-2 px-3 py-1.5 bg-card/50 rounded-lg border border-border/30 text-muted-foreground hover:text-foreground transition-all duration-200 cursor-pointer outline-none">
                      <ListOrdered className="w-3 h-3" />
                      <span className="text-xs font-medium">Queue</span>
                      {hasQueuedQuestions && (
                        <>
                          <span className="text-xs font-medium">({queuedQuestions.length})</span>
                          <div
                            className="w-2 h-2 rounded-full animate-pulse"
                            style={{ backgroundColor: '#eab308', flexShrink: 0 }}
                          />
                        </>
                      )}
                    </button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent
                    className="w-80 p-0 !bg-[#1C2333] !border !border-[#2B354A] shadow-lg [&_*]:!text-[#E5E7EB]"
                    align="start"
                    sideOffset={8}
                    style={{ backgroundColor: '#1C2333', borderColor: '#2B354A' }}
                  >
                    <div className="p-3 border-b border-[#2B354A]" style={{ backgroundColor: '#1C2333' }}>
                      <h4 className="text-sm font-medium" style={{ color: '#E5E7EB' }}>Queued Questions</h4>
                      <p className="text-xs mt-1 font-normal" style={{ color: '#A7B1C2' }}>
                        {hasQueuedQuestions ? 'Will be processed in order' : 'No questions in queue'}
                      </p>
                    </div>
                    {hasQueuedQuestions ? (
                      <>
                        <div className="max-h-60 overflow-y-auto" style={{ backgroundColor: '#1C2333' }}>
                          {queuedQuestions.map((question, index) => (
                            <div
                              key={index}
                              className="px-3 py-2 border-b border-[#2B354A] last:border-0 hover:bg-[#2B354A]/50 transition-colors"
                              style={{ backgroundColor: '#1C2333' }}
                            >
                              <div className="flex items-center gap-2">
                                <span className="text-xs font-medium flex-shrink-0" style={{ color: '#A7B1C2' }}>
                                  {index + 1}.
                                </span>
                                <p className="text-sm flex-1 line-clamp-2" style={{ color: '#E5E7EB' }}>{question}</p>
                                {onCancelQueuedQuestion && (
                                  <button
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      onCancelQueuedQuestion(index);
                                    }}
                                    className="flex-shrink-0 p-0.5 rounded hover:bg-red-400/10 transition-colors group/trash"
                                    title="Remove from queue"
                                  >
                                    <Trash2 className="group-hover/trash:text-red-400 transition-colors" style={{ width: '14px', height: '14px', color: '#A7B1C2' }} />
                                  </button>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                        {queuedQuestions.length > 1 && onCancelQueuedQuestion && (
                          <div className="p-2 border-t border-[#2B354A]" style={{ backgroundColor: '#1C2333' }}>
                            <button
                              onClick={() => {
                                for (let i = queuedQuestions.length - 1; i >= 0; i--) {
                                  onCancelQueuedQuestion(i);
                                }
                                setIsQueueOpen(false);
                              }}
                              className="w-full text-xs py-1.5 rounded hover:bg-red-400/10 transition-colors hover:text-red-400"
                              style={{ color: '#A7B1C2' }}
                            >
                              Clear all
                            </button>
                          </div>
                        )}
                      </>
                    ) : (
                      <div className="p-4 text-center" style={{ backgroundColor: '#1C2333' }}>
                        <p className="text-xs" style={{ color: '#A7B1C2' }}>
                          Questions submitted while processing will appear here
                        </p>
                      </div>
                    )}
                  </DropdownMenuContent>
                </DropdownMenu>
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