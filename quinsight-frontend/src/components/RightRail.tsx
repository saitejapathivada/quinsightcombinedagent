import { Card } from "./ui/card";
import { Separator } from "./ui/separator";
// Database import kept for future use when Redshift cost is enabled
// @ts-ignore - intentionally keeping unused imports for future use
import { DollarSign, MessageSquare, Zap, Database, Server, TrendingUp, Calendar } from "lucide-react";

import { SessionMetrics, InfrastructureSpend } from "../services/api";

interface RightRailProps {
  sessionMetrics?: SessionMetrics | null;
  infrastructureSpend?: InfrastructureSpend | null;
}

export function RightRail({ sessionMetrics, infrastructureSpend }: RightRailProps) {
  // Use API data only - no mock data fallback
  const sessionStats = sessionMetrics || {
    questionsAsked: 0,
    inputTokens: 0,
    outputTokens: 0,
    cost: {
      bedrock: 0,
      llm: 0,
      redshift: 0,
      infrastructure: 0,
      total: 0
    }
  };

  const totalSessionCost = sessionStats.cost.total;

  const formatCurrency = (amount: number) => `$${amount.toFixed(4)}`;
  const formatTokens = (tokens: number) => tokens.toLocaleString();

  // Helper function to calculate days from period
  const calculateDaysFromPeriod = (start: string, end: string): number => {
    try {
      const startDate = new Date(start);
      const endDate = new Date(end);
      const diffTime = Math.abs(endDate.getTime() - startDate.getTime());
      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
      return diffDays;
    } catch {
      return 30; // Default fallback
    }
  };

  return (
    <div className="p-6 space-y-6">
      <div className="space-y-6">
        {/* Session Statistics */}
        <div>
          <div className="flex items-center gap-2 mb-4">
            <MessageSquare className="w-4 h-4 text-orange-400" />
            <h2 className="font-medium text-orange-300">Current Session</h2>
          </div>
          
          <Card className="p-4 bg-card/50 border-border/50">
            <div className="space-y-4">
              {/* Questions Asked */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <MessageSquare className="w-3 h-3 text-orange-400" />
                  <span className="text-sm text-orange-200">Questions</span>
                </div>
                <span className="font-medium text-orange-100">{sessionStats.questionsAsked}</span>
              </div>

              <Separator className="bg-border/30" />

              {/* Token Usage */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Zap className="w-3 h-3 text-orange-400" />
                    <span className="text-sm text-orange-200">Input Tokens</span>
                  </div>
                  <span className="font-medium text-orange-100">{formatTokens(sessionStats.inputTokens)}</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Zap className="w-3 h-3 text-orange-400" />
                    <span className="text-sm text-orange-200">Output Tokens</span>
                  </div>
                  <span className="font-medium text-orange-100">{formatTokens(sessionStats.outputTokens)}</span>
                </div>
              </div>

              <Separator className="bg-border/30" />

              {/* Cost Breakdown */}
              <div className="space-y-2">
                <h4 className="text-sm font-medium text-orange-300">Cost Breakdown</h4>
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Server className="w-3 h-3 text-orange-400" />
                      <span className="text-xs text-orange-200">Bedrock</span>
                    </div>
                    <span className="text-xs font-medium text-orange-100">{formatCurrency(sessionStats.cost.bedrock)}</span>
                  </div>
                  {/* Hidden cost items - can be enabled when APIs are ready */}
                  {/* <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Zap className="w-3 h-3 text-orange-400" />
                      <span className="text-xs text-orange-200">LLM</span>
                    </div>
                    <span className="text-xs font-medium text-orange-100">{formatCurrency(sessionStats.cost.llm)}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Database className="w-3 h-3 text-orange-400" />
                      <span className="text-xs text-orange-200">Redshift</span>
                    </div>
                    <span className="text-xs font-medium text-orange-100">{formatCurrency(sessionStats.cost.redshift)}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Server className="w-3 h-3 text-orange-400" />
                      <span className="text-xs text-orange-200">Infrastructure</span>
                    </div>
                    <span className="text-xs font-medium text-orange-100">{formatCurrency(sessionStats.cost.infrastructure)}</span>
                  </div> */}
                </div>
              </div>

              <Separator className="bg-border/30" />

              {/* Total Session Cost */}
              <div className="flex items-center justify-between bg-orange-500/10 p-2 rounded">
                <div className="flex items-center gap-2">
                  <DollarSign className="w-3 h-3 text-orange-400" />
                  <span className="text-sm font-medium text-orange-300">Session Total</span>
                </div>
                <span className="font-semibold text-orange-100">{formatCurrency(totalSessionCost)}</span>
              </div>
            </div>
          </Card>
        </div>

        {/* 30-Day Spend */}
        <div>
          <div className="flex items-center gap-2 mb-4">
            <Calendar className="w-4 h-4 text-emerald-400" />
            <h2 className="font-medium text-emerald-300">
              {infrastructureSpend?.period 
                ? `Last ${calculateDaysFromPeriod(infrastructureSpend.period.start, infrastructureSpend.period.end)} Days`
                : 'Last 30 Days'
              }
            </h2>
          </div>
          
          <Card className="p-4 bg-card/50 border-border/50">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <DollarSign className="w-4 h-4 text-emerald-400" />
                  <span className="text-sm text-emerald-200">Infrastructure Spend</span>
                </div>
                <span className="font-semibold text-emerald-100">
                  {formatCurrency(infrastructureSpend?.total_spend || 0)}
                </span>
              </div>
              
              {infrastructureSpend ? (
                <>
              <div className="bg-emerald-500/10 p-3 rounded">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="w-3 h-3 text-emerald-400" />
                  <span className="text-xs text-emerald-300">Trend Analysis</span>
                </div>
                    <p className="text-xs text-emerald-200">
                      {infrastructureSpend.trend_percentage > 0 ? '+' : ''}
                      {infrastructureSpend.trend_percentage.toFixed(1)}% vs previous period
                    </p>
                    <p className="text-xs text-emerald-200/70">
                      Daily avg: {formatCurrency(infrastructureSpend.daily_average)}
                    </p>
              </div>

              <div className="space-y-1">
                <div className="text-xs text-emerald-200/70">Top cost centers:</div>
                <div className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-emerald-200">Compute</span>
                    <span className="text-emerald-100">
                      {infrastructureSpend.cost_centers.Compute.percentage.toFixed(2)}%
                    </span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-emerald-200">Storage</span>
                    <span className="text-emerald-100">
                      {infrastructureSpend.cost_centers.Storage.percentage.toFixed(2)}%
                    </span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-emerald-200">Network</span>
                    <span className="text-emerald-100">
                      {infrastructureSpend.cost_centers.Network.percentage.toFixed(2)}%
                    </span>
                  </div>
                </div>
              </div>
                </>
              ) : (
                <p className="text-xs text-emerald-200/60 italic">
                  Infrastructure spend data not available. Waiting for API response...
                </p>
              )}
            </div>
          </Card>
        </div>

        {/* Since Inception - Hidden until API is ready */}
      </div>
    </div>
  );
}