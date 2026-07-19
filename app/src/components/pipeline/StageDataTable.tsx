import { useMemo, useState } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import {
  SearchBar,
  FilterPanel,
  FilterChipGroup,
  Select,
  MultiSelect,
  DataTable,
  Badge,
  CompanyChipGroup,
  ExternalLink,
  type ActiveFilter,
  type BadgeVariant,
} from "@/components/common";
import type { PipelineStageRecord } from "@/types/pipeline";
import type { CredibilityLabel } from "@/types/api";
import { formatDate } from "@/utils/formatDate";
import { cn } from "@/utils/cn";

const STATUS_VARIANT: Record<PipelineStageRecord["status"], BadgeVariant> = {
  passed: "success",
  rejected: "danger",
  merged: "info",
};

const TIER_VARIANT: Record<CredibilityLabel, BadgeVariant> = { tier1: "success", tier2: "info", tier3: "neutral" };

interface StageDataTableProps {
  records: PipelineStageRecord[];
  loading?: boolean;
}

/**
 * Pipeline Explorer Sections 3-5 — Filters, Search, and the stage's Data Table (04.md §26-29).
 * Owns its own search/filter/expansion state; this section is the sole consumer of it.
 */
export function StageDataTable({ records, loading }: StageDataTableProps) {
  const [search, setSearch] = useState("");
  const [publisherFilter, setPublisherFilter] = useState<string[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [credibilityFilter, setCredibilityFilter] = useState<string[]>([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const publisherOptions = useMemo(
    () => [...new Set(records.map((record) => record.publisher))].sort().map((value) => ({ value, label: value })),
    [records],
  );

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    return records.filter((record) => {
      const matchesQuery =
        query === "" ||
        record.headline.toLowerCase().includes(query) ||
        record.publisher.toLowerCase().includes(query) ||
        record.id.toLowerCase().includes(query) ||
        (record.summary ?? "").toLowerCase().includes(query) ||
        (record.companies ?? []).some((company) => company.toLowerCase().includes(query));
      const matchesPublisher = publisherFilter.length === 0 || publisherFilter.includes(record.publisher);
      const matchesStatus = statusFilter === "" || record.status === statusFilter;
      const matchesCredibility = credibilityFilter.length === 0 || (record.credibility && credibilityFilter.includes(record.credibility));
      return matchesQuery && matchesPublisher && matchesStatus && matchesCredibility;
    });
  }, [records, search, publisherFilter, statusFilter, credibilityFilter]);

  const activeFilters: ActiveFilter[] = [
    ...publisherFilter.map((value) => ({ id: `publisher:${value}`, label: `Publisher: ${value}` })),
    ...(statusFilter ? [{ id: "status", label: `Status: ${statusFilter}` }] : []),
    ...credibilityFilter.map((value) => ({ id: `credibility:${value}`, label: `Credibility: ${value}` })),
  ];

  function removeFilter(id: string) {
    if (id === "status") return setStatusFilter("");
    const [kind, value] = id.split(":");
    if (kind === "publisher") setPublisherFilter((values) => values.filter((item) => item !== value));
    if (kind === "credibility") setCredibilityFilter((values) => values.filter((item) => item !== value));
  }

  function resetFilters() {
    setPublisherFilter([]);
    setStatusFilter("");
    setCredibilityFilter([]);
  }

  const columns: ColumnDef<PipelineStageRecord>[] = [
    { accessorKey: "headline", header: "Headline" },
    { accessorKey: "publisher", header: "Publisher" },
    {
      accessorKey: "publishedDate",
      header: "Published Date",
      cell: (info) => formatDate(info.getValue<string>()),
    },
    {
      accessorKey: "status",
      header: "Status",
      cell: (info) => {
        const status = info.getValue<PipelineStageRecord["status"]>();
        return <Badge variant={STATUS_VARIANT[status]}>{status}</Badge>;
      },
    },
    {
      accessorKey: "credibility",
      header: "Credibility",
      cell: (info) => {
        const credibility = info.getValue<CredibilityLabel | undefined>();
        return credibility ? <Badge variant={TIER_VARIANT[credibility]}>{credibility}</Badge> : <span className="text-text-muted">—</span>;
      },
    },
    {
      id: "actions",
      header: "",
      enableSorting: false,
      cell: (info) => (
        <ExternalLink
          href={info.row.original.url}
          onClick={(event) => event.stopPropagation()}
          className="text-body-sm"
        >
          Open Source
        </ExternalLink>
      ),
    },
  ];

  return (
    <section>
      <div className="flex flex-wrap items-center justify-between gap-sm">
        <SearchBar
          value={search}
          onChange={setSearch}
          placeholder="Search headline, publisher, company, ID…"
          resultCount={filtered.length}
        />
      </div>
      <FilterPanel onReset={resetFilters} className="mt-sm">
        <MultiSelect values={publisherFilter} onChange={setPublisherFilter} options={publisherOptions} placeholder="Publisher" className="w-44" />
        <Select
          value={statusFilter}
          onChange={setStatusFilter}
          options={[
            { value: "passed", label: "Passed" },
            { value: "rejected", label: "Rejected" },
            { value: "merged", label: "Merged" },
          ]}
          placeholder="All statuses"
          aria-label="Filter by status"
          className="w-40"
        />
        <MultiSelect
          values={credibilityFilter}
          onChange={setCredibilityFilter}
          options={[
            { value: "tier1", label: "Tier 1" },
            { value: "tier2", label: "Tier 2" },
            { value: "tier3", label: "Tier 3" },
          ]}
          placeholder="Credibility"
          className="w-44"
        />
      </FilterPanel>
      <FilterChipGroup filters={activeFilters} onRemove={removeFilter} onClearAll={resetFilters} className="mt-sm" />

      <div className="mt-md">
        <DataTable
          data={filtered}
          columns={columns}
          getRowId={(record) => record.id}
          expandedRowId={expandedId}
          onRowClick={(record) => setExpandedId((current) => (current === record.id ? null : record.id))}
          loading={loading}
          emptyTitle="No articles match"
          emptyDescription="Try adjusting your search or filters."
          renderExpandedRow={(record) => (
            <div className="grid gap-sm text-body-sm">
              {record.summary && <p className="text-text-primary">{record.summary}</p>}
              {record.companies && record.companies.length > 0 && <CompanyChipGroup companies={record.companies} />}
              <div className={cn("grid grid-cols-2 gap-sm")}>
                <div>
                  <p className="text-caption text-text-muted">Reason</p>
                  <p className="text-text-primary">{record.reason}</p>
                </div>
                <div>
                  <p className="text-caption text-text-muted">Original URL</p>
                  <ExternalLink href={record.url}>{record.url}</ExternalLink>
                </div>
              </div>
            </div>
          )}
        />
      </div>
    </section>
  );
}
