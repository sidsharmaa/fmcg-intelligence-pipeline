import { ArrowRight } from "lucide-react";
import { cn } from "@/utils/cn";

type ConnectorState = "idle" | "running" | "completed" | "failed";

interface PipelineConnectorProps {
  state?: ConnectorState;
  className?: string;
}

const STATE_STYLES: Record<ConnectorState, string> = {
  idle: "text-text-muted",
  running: "animate-pulse text-info",
  completed: "text-success",
  failed: "text-danger",
};

/** Visually connects pipeline stages — purely informational, never clickable (03.md §38). */
export function PipelineConnector({ state = "idle", className }: PipelineConnectorProps) {
  return (
    <div className={cn("flex items-center justify-center px-xs", className)} aria-hidden="true">
      <ArrowRight size={16} strokeWidth={2} className={STATE_STYLES[state]} />
    </div>
  );
}
