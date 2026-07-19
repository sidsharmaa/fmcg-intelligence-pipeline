import { useMemo, useState } from "react";
import type { LogEntry } from "@/types/dashboard";
import { SearchInput } from "@/components/common/SearchInput";
import { Select } from "@/components/common/Select";
import { EmptyStateCard } from "@/components/common/EmptyStateCard";
import { cn } from "@/utils/cn";

const SEVERITY_STYLES: Record<LogEntry["severity"], string> = {
  DEBUG: "text-text-muted",
  INFO: "text-info",
  WARNING: "text-warning",
  ERROR: "text-danger",
};

const SEVERITY_OPTIONS = [
  { value: "", label: "All severities" },
  { value: "DEBUG", label: "Debug" },
  { value: "INFO", label: "Info" },
  { value: "WARNING", label: "Warning" },
  { value: "ERROR", label: "Error" },
];

interface LogViewerProps {
  entries: LogEntry[];
  className?: string;
}

/** Technical execution log — monospace typography only, read-only (03.md §65, 02.md §17). */
export function LogViewer({ entries, className }: LogViewerProps) {
  const [query, setQuery] = useState("");
  const [severity, setSeverity] = useState("");

  const filtered = useMemo(
    () =>
      entries.filter((entry) => {
        const matchesSeverity = severity === "" || entry.severity === severity;
        const matchesQuery = query === "" || entry.message.toLowerCase().includes(query.toLowerCase());
        return matchesSeverity && matchesQuery;
      }),
    [entries, query, severity],
  );

  return (
    <div className={cn("flex flex-col gap-sm", className)}>
      <div className="flex flex-wrap items-center gap-sm">
        <SearchInput value={query} onChange={setQuery} placeholder="Search logs…" className="max-w-xs" />
        <Select
          value={severity}
          onChange={setSeverity}
          options={SEVERITY_OPTIONS}
          aria-label="Filter by severity"
          className="max-w-[180px]"
        />
      </div>
      {filtered.length === 0 ? (
        <EmptyStateCard title="No log entries" description="No log lines match the current filters." />
      ) : (
        <div className="max-h-80 overflow-auto rounded-lg border border-border bg-surface p-sm">
          {filtered.map((entry, index) => (
            <div key={index} className="flex gap-sm border-b border-border-muted py-xs font-mono text-micro last:border-0">
              <span className="shrink-0 text-text-muted">{entry.timestamp}</span>
              <span className={cn("shrink-0 font-medium", SEVERITY_STYLES[entry.severity])}>{entry.severity}</span>
              <span className="text-text-primary">{entry.message}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
