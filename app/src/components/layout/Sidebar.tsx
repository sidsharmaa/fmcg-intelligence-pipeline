import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Workflow,
  Briefcase,
  BarChart3,
  Settings,
  Play,
  PanelLeftClose,
  PanelLeftOpen,
  X,
} from "lucide-react";
import { Button } from "@/components/common/Button";
import { useExecutionStore } from "@/store/executionStore";
import { useStartExecution } from "@/hooks/useExecution";
import { cn } from "@/utils/cn";

// Fixed order per docs/frontend/01.md §10 and 04.md §5 — must never change.
const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/pipeline", label: "Pipeline Explorer", icon: Workflow, end: false },
  { to: "/deals", label: "Deal Intelligence", icon: Briefcase, end: false },
  { to: "/analytics", label: "Analytics", icon: BarChart3, end: false },
  { to: "/settings", label: "Settings", icon: Settings, end: false },
] as const;

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapsed: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

function NavItems({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  return (
    <nav aria-label="Primary" className="flex flex-col gap-xs">
      {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          title={collapsed ? label : undefined}
          className={({ isActive }) =>
            cn(
              "flex items-center gap-sm rounded-md px-sm py-sm text-sm font-medium transition-colors",
              "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
              isActive
                ? "bg-accent/10 text-accent"
                : "text-text-muted hover:bg-border-muted hover:text-text-primary",
              collapsed && "justify-center",
            )
          }
        >
          <Icon size={18} strokeWidth={2} aria-hidden="true" className="shrink-0" />
          {!collapsed && <span>{label}</span>}
        </NavLink>
      ))}
    </nav>
  );
}

function SidebarFooter({ collapsed }: { collapsed: boolean }) {
  const status = useExecutionStore((state) => state.status);
  const startExecution = useStartExecution();
  const isRunning = status === "Running";

  return (
    <div className="flex flex-col gap-sm border-t border-border pt-md">
      {/* Run Pipeline — reachable from every page (01.md §17); wired to the global execution flow. */}
      <Button
        type="button"
        title="Run Pipeline"
        onClick={() => startExecution.mutate(undefined)}
        disabled={isRunning || startExecution.isPending}
        loading={startExecution.isPending}
        leftIcon={collapsed || startExecution.isPending ? undefined : Play}
        fullWidth
        className={collapsed ? "!px-0" : undefined}
      >
        {collapsed ? <Play size={16} strokeWidth={2.5} aria-hidden="true" /> : "Run Pipeline"}
      </Button>
      {!collapsed && (
        <div className="px-xs text-xs text-text-muted">
          <p>Status: {status}</p>
          <p>v0.1.0</p>
        </div>
      )}
    </div>
  );
}

export function Sidebar({ collapsed, onToggleCollapsed, mobileOpen, onCloseMobile }: SidebarProps) {
  return (
    <>
      {/* Desktop / tablet — static, collapsible rail (02.md §98) */}
      <aside
        className={cn(
          "fixed bottom-0 left-0 top-[var(--header-height)] z-20 hidden flex-col justify-between",
          "border-r border-border bg-surface px-sm py-md transition-[width] duration-150 md:flex",
          collapsed ? "w-[64px]" : "w-[var(--sidebar-width)]",
        )}
      >
        <NavItems collapsed={collapsed} />
        <div className="flex flex-col gap-sm">
          <SidebarFooter collapsed={collapsed} />
          <button
            type="button"
            onClick={onToggleCollapsed}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className={cn(
              "flex items-center justify-center rounded-md p-sm text-text-muted",
              "transition-colors hover:bg-border-muted hover:text-text-primary",
              "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
            )}
          >
            {collapsed ? (
              <PanelLeftOpen size={16} aria-hidden="true" />
            ) : (
              <PanelLeftClose size={16} aria-hidden="true" />
            )}
          </button>
        </div>
      </aside>

      {/* Mobile — drawer overlay (02.md §98, 07.md §48) */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <div
            className="absolute inset-0 bg-black/40"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside className="absolute inset-y-0 left-0 flex w-[var(--sidebar-width)] flex-col justify-between border-r border-border bg-surface px-sm py-md">
            <div>
              <div className="mb-md flex items-center justify-between px-xs">
                <span className="text-sm font-semibold text-text-primary">Navigation</span>
                <button
                  type="button"
                  onClick={onCloseMobile}
                  aria-label="Close navigation"
                  className="rounded-md p-xs text-text-muted hover:bg-border-muted hover:text-text-primary"
                >
                  <X size={16} aria-hidden="true" />
                </button>
              </div>
              <NavItems collapsed={false} onNavigate={onCloseMobile} />
            </div>
            <SidebarFooter collapsed={false} />
          </aside>
        </div>
      )}
    </>
  );
}
