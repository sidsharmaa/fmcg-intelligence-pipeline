import { Moon, Sun, Monitor, Radio, Menu } from "lucide-react";
import { useExecutionStore } from "@/store/executionStore";
import { useThemeStore } from "@/store/themeStore";
import { cn } from "@/utils/cn";
import { formatDateTime } from "@/utils/formatDate";

const STATUS_STYLES: Record<string, string> = {
  Idle: "bg-border-muted text-text-muted",
  Running: "bg-info-soft text-info",
  Completed: "bg-success-soft text-success",
  Failed: "bg-danger-soft text-danger",
  Cancelled: "bg-warning-soft text-warning",
};

const THEME_ORDER = ["light", "dark", "system"] as const;
const THEME_ICON = { light: Sun, dark: Moon, system: Monitor } as const;
const THEME_LABEL = { light: "Light", dark: "Dark", system: "System" } as const;

function ThemeToggle() {
  const theme = useThemeStore((state) => state.theme);
  const setTheme = useThemeStore((state) => state.setTheme);
  const Icon = THEME_ICON[theme];

  function cycleTheme() {
    const nextIndex = (THEME_ORDER.indexOf(theme) + 1) % THEME_ORDER.length;
    setTheme(THEME_ORDER[nextIndex]);
  }

  return (
    <button
      type="button"
      onClick={cycleTheme}
      title={`Theme: ${THEME_LABEL[theme]}. Click to change.`}
      aria-label={`Change theme, currently ${THEME_LABEL[theme]}`}
      className={cn(
        "inline-flex h-8 w-8 items-center justify-center rounded-md text-text-muted",
        "transition-colors hover:bg-border-muted hover:text-text-primary",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
      )}
    >
      <Icon size={16} strokeWidth={2} aria-hidden="true" />
    </button>
  );
}

interface HeaderProps {
  onOpenMobileNav: () => void;
  lastRunTimestamp?: string | null;
}

export function Header({ onOpenMobileNav, lastRunTimestamp }: HeaderProps) {
  // Execution status is global and reflects the same source of truth every page reads (docs/frontend/06.md §21, §63).
  const status = useExecutionStore((state) => state.status);
  const lastRunLabel = lastRunTimestamp ? formatDateTime(lastRunTimestamp) : "No executions yet";

  return (
    <header
      className={cn(
        "fixed inset-x-0 top-0 z-30 flex h-[var(--header-height)] items-center justify-between",
        "border-b border-border bg-surface px-md sm:px-lg",
      )}
    >
      <div className="flex items-center gap-sm">
        <button
          type="button"
          onClick={onOpenMobileNav}
          aria-label="Open navigation"
          className={cn(
            "inline-flex h-8 w-8 items-center justify-center rounded-md text-text-muted md:hidden",
            "transition-colors hover:bg-border-muted hover:text-text-primary",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
          )}
        >
          <Menu size={18} aria-hidden="true" />
        </button>
        <div
          className="flex h-8 w-8 items-center justify-center rounded-md bg-accent text-text-inverse"
          aria-hidden="true"
        >
          <Radio size={16} strokeWidth={2.5} />
        </div>
        <div className="leading-tight">
          <p className="text-sm font-semibold text-text-primary">FMCG Deal Intelligence</p>
          <p className="text-xs text-text-muted">Newsletter Agent</p>
        </div>
      </div>

      <div className="flex items-center gap-md">
        <div className="hidden items-center gap-sm text-xs text-text-muted sm:flex">
          <span>Last run: {lastRunLabel}</span>
          <span
            className={cn(
              "rounded-full px-sm py-[2px] font-medium",
              STATUS_STYLES[status] ?? STATUS_STYLES.Idle,
            )}
          >
            {status}
          </span>
        </div>
        <ThemeToggle />
      </div>
    </header>
  );
}
