import { Clock, BookOpen, Save, MoreVertical, Trash2 } from "lucide-react";
import { SystemHealthDashboard } from "./SystemHealthDashboard";
import { SystemMetrics, FaqQuestion, SavedQuery } from "../services/api";
import { RecentQuery } from "../utils/recentQueries";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";

interface SidebarProps {
  onFaqClick: (questionId: string, questionText: string) => void;
  savedQueries: SavedQuery[];
  // API data - if provided, will be used instead of empty state
  faqQueries?: FaqQuestion[];
  recentQueries?: RecentQuery[];
  systemMetrics?: SystemMetrics | null;
  onRecentQueryClick?: (recentQuery: RecentQuery) => void;
  onDeleteSavedQuery?: (queryId: string) => void;
}

export function Sidebar({ onFaqClick, savedQueries, faqQueries = [], recentQueries = [], systemMetrics, onRecentQueryClick, onDeleteSavedQuery }: SidebarProps) {
  // Use API data only - no hardcoded fallback
  const allSavedQueries = savedQueries;
  
  // Feature flag: Set to true when system health metrics APIs are ready
  const SHOW_SYSTEM_HEALTH_METRICS = false;

  return (
    <aside className="w-72 bg-card border-r border-border h-full overflow-y-auto overscroll-contain scroll-thin">
      <div className="p-4 space-y-6">
        {/* FAQ Section */}
        <div>
          <div className="flex items-center gap-2 mb-3">
            <BookOpen className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-medium text-foreground">FAQ</h3>
          </div>
          <div className="space-y-1">
            {faqQueries.length > 0 ? (
              faqQueries.map((faq) => (
              <button
                  key={faq.id}
                  onClick={() => onFaqClick(faq.id, faq.question)}
                className="w-full text-left text-sm text-muted-foreground hover:text-foreground hover:bg-muted/50 rounded-md px-2 py-1.5 transition-colors"
              >
                  {faq.question}
              </button>
              ))
            ) : (
              <p className="text-xs text-muted-foreground/60 px-2 py-1.5 italic">
                No FAQ queries available. Waiting for API response...
              </p>
            )}
          </div>
        </div>

        {/* Saved Queries Section */}
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Save className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-medium text-foreground">Saved Queries</h3>
            {/* Count badge hidden for now - can be enabled if needed */}
            {/* {savedQueries.length > 0 && (
              <span className="text-xs bg-primary/20 text-primary px-1.5 py-0.5 rounded-full">
                {savedQueries.length}
              </span>
            )} */}
          </div>
          <div className="space-y-1">
            {allSavedQueries.map((query) => (
              <div
                key={query.id}
                className="group relative flex items-center gap-2 hover:bg-muted/50 rounded-md px-2 py-1.5 transition-colors"
              >
                <button
                  onClick={() => onFaqClick(query.id, query.question_text)}
                  className="flex-1 text-left text-sm text-muted-foreground hover:text-foreground transition-colors"
                >
                  {query.question_text}
                </button>
                
                {onDeleteSavedQuery && (
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <button
                        className="p-1 hover:bg-muted rounded-md flex items-center justify-center flex-shrink-0"
                        onClick={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                        }}
                      >
                        <MoreVertical className="w-4 h-4 text-muted-foreground" />
                      </button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" onClick={(e) => e.stopPropagation()}>
                      <DropdownMenuItem
                        variant="destructive"
                        onClick={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          onDeleteSavedQuery(query.id);
                        }}
                      >
                        <Trash2 className="w-4 h-4 mr-2" />
                        Delete
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                )}
              </div>
            ))}
            {allSavedQueries.length === 0 && (
              <p className="text-xs text-muted-foreground/60 px-2 py-1.5 italic">
                No saved queries yet
              </p>
            )}
          </div>
        </div>

        {/* Recent Queries Section */}
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Clock className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-medium text-foreground">Recent Queries</h3>
          </div>
          <div className="space-y-1">
            {recentQueries.length > 0 ? (
              recentQueries.map((query) => (
              <button
                key={query.id}
                  onClick={() => onRecentQueryClick?.(query)}
                className="w-full text-left text-sm text-muted-foreground hover:text-foreground hover:bg-muted/50 rounded-md px-2 py-1.5 transition-colors"
              >
                {query.questionText}
              </button>
              ))
            ) : (
              <p className="text-xs text-muted-foreground/60 px-2 py-1.5 italic">
                No recent queries.
              </p>
            )}
          </div>
        </div>

        {/* System Health Dashboard - Hidden until APIs are ready */}
        {SHOW_SYSTEM_HEALTH_METRICS && (
          <div>
            <SystemHealthDashboard 
              systemMetrics={systemMetrics?.system}
              databaseMetrics={systemMetrics?.database}
            />
          </div>
        )}
      </div>
    </aside>
  );
}