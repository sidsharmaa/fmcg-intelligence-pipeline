import { useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Toaster } from "@/components/common/Toaster";
import { ExecutionBanner } from "@/components/dashboard/ExecutionBanner";
import { useExecutionStore } from "@/store/executionStore";
import { useExecutionStatus } from "@/hooks/useExecution";
import { useNotificationBridge } from "@/hooks/useNotificationBridge";
import { useDashboard } from "@/hooks/useDashboard";
import { useDownloads } from "@/hooks/useDownloads";
import { cn } from "@/utils/cn";

interface AppLayoutProps {
  children: ReactNode;
}

/**
 * Persistent application shell (docs/frontend/04.md §2-6).
 * Only `children` (the routed page) changes between routes — Header, Sidebar,
 * and this wrapper never remount on navigation. Execution status, notifications,
 * and downloads are read here once so no page re-implements its own polling (07.md §22).
 */
export function AppLayout({ children }: AppLayoutProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  useExecutionStatus();
  const liveMessage = useNotificationBridge();

  const executionState = useExecutionStore();
  const { data: dashboard } = useDashboard();
  const { data: downloads } = useDownloads();

  return (
    <div className="min-h-screen bg-background">
      <Header onOpenMobileNav={() => setMobileOpen(true)} lastRunTimestamp={dashboard?.executionTimestamp} />
      <Sidebar
        collapsed={collapsed}
        onToggleCollapsed={() => setCollapsed((value) => !value)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />
      <main
        className={cn(
          "min-h-[calc(100vh-var(--header-height))] pt-[var(--header-height)] transition-[margin] duration-150",
          collapsed ? "md:ml-[64px]" : "md:ml-[var(--sidebar-width)]",
        )}
      >
        <div className="mx-auto w-full max-w-[var(--content-max-width)] px-lg py-xl">
          <ExecutionBanner
            status={executionState.status}
            currentStage={executionState.currentStage}
            progressPercent={executionState.progressPercent}
            message={executionState.message}
            dealCount={dashboard?.kpis.finalDeals}
            downloadsReady={downloads ? downloads.files.some((file) => file.available) : undefined}
            onViewLogs={() => navigate("/pipeline")}
            onRetry={() => navigate("/")}
            className="mb-lg"
          />
          {children}
        </div>
      </main>
      <Toaster />
      <div aria-live="polite" className="sr-only">
        {liveMessage}
      </div>
    </div>
  );
}
