"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

type MarketData = {
  symbol: string;
  current_price: number;
  price_change: number;
  price_change_percent: number;
  volume_24h: number;
  timestamp: string;
  source?: "live" | "fallback";
  warning?: string | null;
};

type StrategySignal = {
  symbol: string;
  decision: "BUY" | "SELL" | "WAIT";
  confidence: number;
  entry_price: number | null;
  stop_loss: number | null;
  take_profit: number | null;
  reason: string;
  timestamp: string;
  source?: "live" | "fallback";
  warning?: string | null;
};

type PerformanceSummary = {
  total_trades: number;
  open_trades: number;
  closed_trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  total_pnl: number;
  average_pnl: number;
};

type JournalPerformance = {
  performance_summary: PerformanceSummary;
  recent_trades: Trade[];
  timestamp: string;
  mode: "paper";
  source?: "live" | "fallback";
  warning?: string | null;
};

type Trade = {
  id: string;
  symbol: string;
  side: "buy" | "sell";
  quantity: number;
  entry_price: number;
  exit_price: number | null;
  status: "open" | "closed";
  opened_at: string;
  closed_at: string | null;
  pnl: number | null;
  mode: "paper";
};

type RiskEvaluation = {
  approved: boolean;
  reason: string;
  risk_reward_ratio: number | null;
  max_risk_percent: number;
  mode: "paper";
  source?: "live" | "fallback";
  warning?: string | null;
};

type EndpointKey = "market" | "strategy" | "performance" | "trades" | "risk";

type EndpointState<T> = {
  data: T | null;
  loading: boolean;
  error: string | null;
  notice: string | null;
};

type DashboardState = {
  market: EndpointState<MarketData>;
  strategy: EndpointState<StrategySignal>;
  performance: EndpointState<JournalPerformance>;
  trades: EndpointState<Trade[]>;
  risk: EndpointState<RiskEvaluation>;
};

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/backend").replace(/\/$/, "");
const CACHE_PREFIX = "ai-paper-trading:";

const initialEndpoint = <T,>(): EndpointState<T> => ({
  data: null,
  loading: true,
  error: null,
  notice: null,
});

const initialState: DashboardState = {
  market: initialEndpoint<MarketData>(),
  strategy: initialEndpoint<StrategySignal>(),
  performance: initialEndpoint<JournalPerformance>(),
  trades: initialEndpoint<Trade[]>(),
  risk: initialEndpoint<RiskEvaluation>(),
};

const demoMarketData: MarketData = {
  symbol: "BTCUSDT",
  current_price: 69000,
  price_change: 345,
  price_change_percent: 0.5,
  volume_24h: 12345,
  timestamp: new Date(0).toISOString(),
};

const demoStrategySignal: StrategySignal = {
  symbol: "BTCUSDT",
  decision: "BUY",
  confidence: 0.72,
  entry_price: 69000,
  stop_loss: 67620,
  take_profit: 71760,
  reason: "Demo paper-trading signal shown while the live strategy endpoint is unavailable.",
  timestamp: new Date(0).toISOString(),
};

const demoPerformance: JournalPerformance = {
  performance_summary: {
    total_trades: 0,
    open_trades: 0,
    closed_trades: 0,
    wins: 0,
    losses: 0,
    win_rate: 0,
    total_pnl: 0,
    average_pnl: 0,
  },
  recent_trades: [],
  timestamp: new Date(0).toISOString(),
  mode: "paper",
};

const demoRiskEvaluation: RiskEvaluation = {
  approved: true,
  reason: "Demo risk check passed for paper trading",
  risk_reward_ratio: 2,
  max_risk_percent: 1,
  mode: "paper",
};

const fallbackData = {
  market: demoMarketData,
  strategy: demoStrategySignal,
  performance: demoPerformance,
  trades: [] as Trade[],
  risk: demoRiskEvaluation,
} satisfies Record<EndpointKey, unknown>;

const endpointLabels: Record<EndpointKey, string> = {
  market: "GET /market/btc",
  strategy: "GET /strategy/btc",
  performance: "GET /journal/performance",
  trades: "GET /trades",
  risk: "POST /risk/evaluate",
};

const navItems = [
  ["Dashboard", "/"],
  ["Market Data", "/market-data"],
  ["Strategy", "/strategy"],
  ["Risk", "/risk"],
  ["Journal", "/journal"],
] as const;

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new Error(`${response.status} ${response.statusText}${message ? ` - ${message}` : ""}`);
  }

  return response.json() as Promise<T>;
}

function readCache<T>(endpoint: EndpointKey): T | null {
  if (typeof window === "undefined") return null;

  const cached = window.localStorage.getItem(`${CACHE_PREFIX}${endpoint}`);
  if (!cached) return null;

  try {
    return JSON.parse(cached) as T;
  } catch {
    return null;
  }
}

function writeCache<T>(endpoint: EndpointKey, data: T) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(`${CACHE_PREFIX}${endpoint}`, JSON.stringify(data));
}

async function readErrorMessage(response: Response) {
  const text = await response.text();
  if (!text) return "";

  try {
    const parsed = JSON.parse(text) as { detail?: unknown; message?: unknown };
    const detail = parsed.detail ?? parsed.message;
    return typeof detail === "string" ? detail : JSON.stringify(detail ?? parsed);
  } catch {
    return text;
  }
}

const money = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
});

const number = new Intl.NumberFormat("en-US", {
  maximumFractionDigits: 2,
});

function classNames(...values: Array<string | false | null | undefined>) {
  return values.filter(Boolean).join(" ");
}

function endpointError(endpoint: EndpointKey, caught: unknown) {
  console.error(`${endpointLabels[endpoint]} failed`, caught);
  return `${endpointLabels[endpoint]} is unavailable. Showing cached or demo paper-trading data.`;
}

function backendFallbackNotice(endpoint: EndpointKey, data: unknown) {
  if (!data || typeof data !== "object" || !("source" in data) || data.source !== "fallback") return null;
  const warning = "warning" in data && typeof data.warning === "string" ? data.warning : null;
  return warning ?? `${endpointLabels[endpoint]} returned backend fallback data.`;
}

export default function DashboardPage() {
  const [state, setState] = useState<DashboardState>(initialState);
  const [refreshing, setRefreshing] = useState(false);
  const pathname = usePathname();

  const normalizedPathname = useMemo(() => {
    if (!pathname || pathname === "/") return "/";
    return pathname.replace(/\/+$/, "");
  }, [pathname]);

  const activeSection = useMemo(() => {
    return navItems.find(([, href]) => href === normalizedPathname)?.[0] ?? "Dashboard";
  }, [normalizedPathname]);

  const setEndpoint = useCallback(<T,>(endpoint: EndpointKey, value: EndpointState<T>) => {
    setState((current) => ({
      ...current,
      [endpoint]: value,
    }));
  }, []);

  const loadEndpoint = useCallback(
    async <T,>(endpoint: EndpointKey, request: () => Promise<T>) => {
      setState((current) => ({
        ...current,
        [endpoint]: { ...current[endpoint], loading: true, error: null, notice: null },
      }));

      try {
        const data = await request();
        writeCache(endpoint, data);
        setEndpoint<T>(endpoint, { data, loading: false, error: null, notice: backendFallbackNotice(endpoint, data) });
      } catch (caught) {
        setState((current) => {
          const previous = current[endpoint].data as T | null;
          const cached = readCache<T>(endpoint);
          const fallback = fallbackData[endpoint] as T;

          return {
            ...current,
            [endpoint]: {
              data: previous ?? cached ?? fallback,
              loading: false,
              notice: null,
              error: endpointError(endpoint, caught),
            },
          };
        });
      }
    },
    [setEndpoint],
  );

  const loadDashboard = useCallback(async () => {
    setRefreshing(true);

    await Promise.allSettled([
      loadEndpoint("market", () => fetchJson<MarketData>("/market/btc")),
      loadEndpoint("strategy", () => fetchJson<StrategySignal>("/strategy/btc")),
      loadEndpoint("performance", () => fetchJson<JournalPerformance>("/journal/performance")),
      loadEndpoint("trades", () => fetchJson<Trade[]>("/trades")),
    ]);

    setRefreshing(false);
  }, [loadEndpoint]);

  useEffect(() => {
    setState((current) => ({
      market: { ...current.market, data: readCache<MarketData>("market") ?? current.market.data },
      strategy: { ...current.strategy, data: readCache<StrategySignal>("strategy") ?? current.strategy.data },
      performance: {
        ...current.performance,
        data: readCache<JournalPerformance>("performance") ?? current.performance.data,
      },
      trades: { ...current.trades, data: readCache<Trade[]>("trades") ?? current.trades.data },
      risk: { ...current.risk, data: readCache<RiskEvaluation>("risk") ?? current.risk.data },
    }));
    void loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (normalizedPathname === "/") return;

    const sectionId = normalizedPathname.replace("/", "");
    document.getElementById(sectionId)?.scrollIntoView({ block: "start" });
  }, [normalizedPathname]);

  useEffect(() => {
    const signal = state.strategy.data;

    if (!signal || signal.decision === "WAIT" || !signal.entry_price) {
      setEndpoint<RiskEvaluation>("risk", { data: null, loading: false, error: null, notice: null });
      return;
    }

    void loadEndpoint("risk", () =>
      fetchJson<RiskEvaluation>("/risk/evaluate", {
        method: "POST",
        body: JSON.stringify({
          symbol: signal.symbol,
          decision: signal.decision,
          confidence: signal.confidence,
          entry_price: signal.entry_price,
          stop_loss: signal.stop_loss,
          take_profit: signal.take_profit,
        }),
      }),
    );
  }, [loadEndpoint, setEndpoint, state.strategy.data]);

  const market = state.market.data;
  const strategy = state.strategy.data;
  const performance = state.performance.data;
  const trades = state.trades.data ?? [];
  const summary = performance?.performance_summary;

  const riskStatus = useMemo(() => {
    if (state.risk.loading) return "Loading";
    if (state.risk.data) return state.risk.data.approved ? "Risk Ready" : "Rejected";
    if (strategy?.decision === "WAIT") return "Standby";
    if (state.risk.error) return "Unavailable";
    return "Guarded";
  }, [state.risk, strategy]);

  return (
    <main className="min-h-screen scroll-smooth" id="dashboard">
      <div className="flex min-h-screen">
        <aside className="hidden w-72 shrink-0 border-r border-white/10 bg-black/30 px-6 py-6 backdrop-blur xl:block">
          <div className="flex items-center gap-3">
            <div className="grid h-11 w-11 place-items-center rounded-lg border border-cyan-300/40 bg-cyan-300/10 text-lg font-black text-cyan-200">
              AI
            </div>
            <div>
              <p className="text-sm uppercase tracking-[0.28em] text-cyan-200/70">Paper</p>
              <h1 className="text-lg font-semibold text-white">Trading Console</h1>
            </div>
          </div>

          <nav className="mt-10 space-y-2 text-sm">
            {navItems.map(([item, href]) => (
              <Link
                key={item}
                href={href}
                aria-current={activeSection === item ? "page" : undefined}
                className={classNames(
                  "block rounded-md px-4 py-3 transition hover:border-cyan-300/30 hover:bg-cyan-300/10 hover:text-cyan-100",
                  activeSection === item
                    ? "border border-cyan-300/30 bg-cyan-300/10 text-cyan-100"
                    : "border border-transparent text-slate-400",
                )}
              >
                {item}
              </Link>
            ))}
          </nav>

          <div className="mt-10 rounded-lg border border-emerald-300/20 bg-emerald-300/10 p-4">
            <p className="text-xs uppercase tracking-[0.24em] text-emerald-200/80">Mode</p>
            <p className="mt-2 text-sm text-emerald-100">Paper trading only</p>
            <p className="mt-2 text-xs leading-5 text-slate-400">No broker connection. No real-money execution.</p>
          </div>
        </aside>

        <section className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-10 border-b border-white/10 bg-[#05070b]/80 px-4 py-4 backdrop-blur md:px-8">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.32em] text-cyan-200/70">Autonomous AI MVP</p>
                <h2 className="mt-1 text-2xl font-semibold text-white md:text-3xl">Live Paper Trading Dashboard</h2>
              </div>
              <button
                onClick={() => void loadDashboard()}
                disabled={refreshing}
                aria-busy={refreshing}
                className="inline-flex h-11 items-center justify-center rounded-md border border-cyan-300/30 bg-cyan-300/10 px-5 text-sm font-semibold text-cyan-100 shadow-glow transition hover:bg-cyan-300/20 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {refreshing ? "Refreshing..." : "Refresh live data"}
              </button>
            </div>
          </header>

          <div className="px-4 py-6 md:px-8">
            <section className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
              <MetricCard
                id="market-data"
                label="BTC live price"
                value={market ? money.format(market.current_price) : "--"}
                detail={
                  market
                    ? `${market.symbol} ${number.format(market.price_change_percent)}% 24h`
                    : "Waiting for market feed"
                }
                loading={state.market.loading}
                error={state.market.error}
                notice={state.market.notice}
                tone={market && market.price_change_percent >= 0 ? "positive" : "negative"}
              />
              <MetricCard
                id="strategy"
                label="AI strategy decision"
                value={strategy?.decision ?? "--"}
                detail={strategy ? `${Math.round(strategy.confidence * 100)}% confidence` : "Evaluating signal"}
                loading={state.strategy.loading}
                error={state.strategy.error}
                notice={state.strategy.notice}
                tone={strategy?.decision === "BUY" ? "positive" : strategy?.decision === "SELL" ? "negative" : "neutral"}
              />
              <MetricCard
                id="risk"
                label="Risk status"
                value={riskStatus}
                detail={state.risk.data?.reason ?? "Paper risk guard active"}
                loading={state.risk.loading}
                error={state.risk.error}
                notice={state.risk.notice}
                tone={state.risk.data?.approved ? "positive" : state.risk.data ? "negative" : "neutral"}
              />
              <MetricCard
                id="journal"
                label="Total trades"
                value={summary ? String(summary.total_trades) : "--"}
                detail={summary ? `${summary.open_trades} open / ${summary.closed_trades} closed` : "Journal loading"}
                loading={state.performance.loading}
                error={state.performance.error}
                notice={state.performance.notice}
                tone="neutral"
              />
              <MetricCard
                label="Win rate"
                value={summary ? `${number.format(summary.win_rate)}%` : "--"}
                detail={summary ? `${summary.wins} wins / ${summary.losses} losses` : "Awaiting closed trades"}
                loading={state.performance.loading}
                error={state.performance.error}
                notice={state.performance.notice}
                tone="positive"
              />
              <MetricCard
                label="Total PnL"
                value={summary ? money.format(summary.total_pnl) : "--"}
                detail="Closed paper trades only"
                loading={state.performance.loading}
                error={state.performance.error}
                notice={state.performance.notice}
                tone={summary && summary.total_pnl < 0 ? "negative" : "positive"}
              />
            </section>

            <section className="mt-6 grid gap-6 2xl:grid-cols-[1fr_380px]">
              <div className="rounded-lg border border-white/10 bg-white/[0.04] shadow-glow">
                <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
                  <div>
                    <h3 className="font-semibold text-white">Live Paper Trades</h3>
                    <p className="mt-1 text-xs text-slate-400">In-memory paper positions from GET /trades</p>
                  </div>
                  <span className="rounded-md border border-emerald-300/25 bg-emerald-300/10 px-3 py-1 text-xs font-medium text-emerald-100">
                    Paper only
                  </span>
                </div>
                {state.trades.error ? <InlineError message={state.trades.error} /> : null}
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[760px] text-left text-sm">
                    <thead className="text-xs uppercase tracking-[0.18em] text-slate-500">
                      <tr>
                        <th className="px-5 py-4 font-medium">Symbol</th>
                        <th className="px-5 py-4 font-medium">Side</th>
                        <th className="px-5 py-4 font-medium">Entry Price</th>
                        <th className="px-5 py-4 font-medium">Status</th>
                        <th className="px-5 py-4 font-medium">PnL</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/10">
                      {state.trades.loading ? (
                        <TableSkeleton />
                      ) : trades.length > 0 ? (
                        trades.map((trade) => <TradeRow key={trade.id} trade={trade} />)
                      ) : (
                        <tr>
                          <td colSpan={5} className="px-5 py-10 text-center text-slate-400">
                            No paper trades yet.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              <aside className="rounded-lg border border-white/10 bg-white/[0.04] p-5 shadow-glow">
                <p className="text-xs uppercase tracking-[0.24em] text-cyan-200/70">Strategy reason</p>
                {state.strategy.loading ? (
                  <div className="mt-4 space-y-3">
                    <div className="h-4 animate-pulse rounded bg-white/10" />
                    <div className="h-4 w-4/5 animate-pulse rounded bg-white/10" />
                    <div className="h-4 w-2/3 animate-pulse rounded bg-white/10" />
                  </div>
                ) : state.strategy.error ? (
                  <InlineError message={state.strategy.error} />
                ) : (
                  <>
                    <p className="mt-4 text-sm leading-6 text-slate-300">
                      {strategy?.reason ?? "No strategy signal available."}
                    </p>
                    <div className="mt-6 grid grid-cols-2 gap-3 text-sm">
                      <SignalField label="Entry" value={strategy?.entry_price ? money.format(strategy.entry_price) : "--"} />
                      <SignalField label="Stop" value={strategy?.stop_loss ? money.format(strategy.stop_loss) : "--"} />
                      <SignalField label="Target" value={strategy?.take_profit ? money.format(strategy.take_profit) : "--"} />
                      <SignalField label="Mode" value="Paper" />
                    </div>
                  </>
                )}
              </aside>
            </section>
          </div>
        </section>
      </div>
    </main>
  );
}

function MetricCard({
  id,
  label,
  value,
  detail,
  loading,
  error,
  notice,
  tone,
}: {
  id?: string;
  label: string;
  value: string;
  detail: string;
  loading: boolean;
  error: string | null;
  notice: string | null;
  tone: "positive" | "negative" | "neutral";
}) {
  const toneClass =
    tone === "positive" ? "text-emerald-200" : tone === "negative" ? "text-red-200" : "text-cyan-100";

  return (
    <article id={id} className="scroll-mt-28 rounded-lg border border-white/10 bg-white/[0.04] p-5 shadow-glow">
      <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{label}</p>
      {loading ? (
        <div className="mt-4 h-9 w-36 animate-pulse rounded bg-white/10" />
      ) : (
        <p className={classNames("mt-3 text-3xl font-semibold", toneClass)}>{value}</p>
      )}
      <p className="mt-3 text-sm text-slate-400">{detail}</p>
      {notice ? <InlineNotice message={notice} /> : null}
      {error ? <InlineError message={error} /> : null}
    </article>
  );
}

function InlineNotice({ message }: { message: string }) {
  return (
    <div className="mt-4 rounded-md border border-amber-300/30 bg-amber-300/10 px-3 py-2 text-xs leading-5 text-amber-100">
      {message}
    </div>
  );
}

function InlineError({ message }: { message: string }) {
  return (
    <div className="mt-4 rounded-md border border-red-400/30 bg-red-400/10 px-3 py-2 text-xs leading-5 text-red-100">
      {message}
    </div>
  );
}

function TradeRow({ trade }: { trade: Trade }) {
  const pnl = trade.pnl ?? 0;

  return (
    <tr className="text-slate-300">
      <td className="px-5 py-4 font-medium text-white">{trade.symbol}</td>
      <td className="px-5 py-4">
        <span
          className={classNames(
            "rounded-md px-2.5 py-1 text-xs font-semibold uppercase",
            trade.side === "buy" ? "bg-emerald-300/10 text-emerald-200" : "bg-red-300/10 text-red-200",
          )}
        >
          {trade.side}
        </span>
      </td>
      <td className="px-5 py-4">{money.format(trade.entry_price)}</td>
      <td className="px-5 py-4">
        <span className="rounded-md border border-white/10 bg-white/5 px-2.5 py-1 text-xs font-medium uppercase text-slate-300">
          {trade.status}
        </span>
      </td>
      <td className={classNames("px-5 py-4 font-medium", pnl < 0 ? "text-red-200" : "text-emerald-200")}>
        {trade.pnl === null ? "--" : money.format(trade.pnl)}
      </td>
    </tr>
  );
}

function TableSkeleton() {
  return Array.from({ length: 4 }).map((_, index) => (
    <tr key={index}>
      {Array.from({ length: 5 }).map((__, cellIndex) => (
        <td key={cellIndex} className="px-5 py-4">
          <div className="h-4 animate-pulse rounded bg-white/10" />
        </td>
      ))}
    </tr>
  ));
}

function SignalField({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-white/10 bg-black/20 p-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 text-sm font-semibold text-white">{value}</p>
    </div>
  );
}
