import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
} from "@tanstack/react-table";
import { Fragment, useState, type ReactNode } from "react";
import { ArrowUp, ArrowDown, ChevronsUpDown } from "lucide-react";
import { EmptyStateCard } from "./EmptyStateCard";
import { LoadingCard } from "./LoadingCard";
import { cn } from "@/utils/cn";

interface DataTableProps<T> {
  data: T[];
  columns: ColumnDef<T>[];
  getRowId: (row: T) => string;
  expandedRowId?: string | null;
  onRowClick?: (row: T) => void;
  renderExpandedRow?: (row: T) => ReactNode;
  loading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  className?: string;
}

/**
 * Structured dataset display (03.md §53). Toolbar, search, filters, and pagination are
 * separate composites — this component owns only header/rows/sorting/expansion.
 */
export function DataTable<T>({
  data,
  columns,
  getRowId,
  expandedRowId,
  onRowClick,
  renderExpandedRow,
  loading,
  emptyTitle = "No records",
  emptyDescription = "There is nothing to show yet.",
  className,
}: DataTableProps<T>) {
  const [sorting, setSorting] = useState<SortingState>([]);

  const table = useReactTable({
    data,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  if (loading) return <LoadingCard lines={5} />;
  if (data.length === 0) return <EmptyStateCard title={emptyTitle} description={emptyDescription} />;

  return (
    <div className={cn("overflow-auto rounded-lg border border-border bg-surface", className)}>
      <table className="w-full border-collapse text-left text-body-sm">
        <thead>
          {table.getHeaderGroups().map((headerGroup) => (
            <tr key={headerGroup.id} className="border-b border-border bg-border-muted/40">
              {headerGroup.headers.map((header) => {
                const sortable = header.column.getCanSort();
                const sortDirection = header.column.getIsSorted();
                return (
                  <th key={header.id} className="px-sm py-sm font-medium text-text-muted">
                    {sortable ? (
                      <button
                        type="button"
                        onClick={header.column.getToggleSortingHandler()}
                        className="inline-flex items-center gap-xs hover:text-text-primary"
                      >
                        {flexRender(header.column.columnDef.header, header.getContext())}
                        {sortDirection === "asc" && <ArrowUp size={12} aria-hidden="true" />}
                        {sortDirection === "desc" && <ArrowDown size={12} aria-hidden="true" />}
                        {!sortDirection && <ChevronsUpDown size={12} aria-hidden="true" className="opacity-40" />}
                      </button>
                    ) : (
                      flexRender(header.column.columnDef.header, header.getContext())
                    )}
                  </th>
                );
              })}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => {
            const rowId = getRowId(row.original);
            const expanded = expandedRowId === rowId;
            return (
              <Fragment key={row.id}>
                <tr
                  onClick={() => onRowClick?.(row.original)}
                  className={cn(
                    "border-b border-border transition-colors last:border-0",
                    onRowClick && "cursor-pointer hover:bg-border-muted/50",
                    expanded && "bg-accent/5",
                  )}
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="px-sm py-sm text-text-primary">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
                {expanded && renderExpandedRow && (
                  <tr className="border-b border-border bg-background">
                    <td colSpan={row.getVisibleCells().length} className="px-md py-md">
                      {renderExpandedRow(row.original)}
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
