import { ChevronLeft, ChevronRight } from "lucide-react";
import { IconButton } from "./IconButton";
import { cn } from "@/utils/cn";

interface PaginationProps {
  /** 1-indexed current page. */
  page: number;
  pageCount: number;
  onPageChange: (page: number) => void;
  className?: string;
}

/** Large datasets are paginated; infinite scrolling is prohibited (02.md §62). */
export function Pagination({ page, pageCount, onPageChange, className }: PaginationProps) {
  if (pageCount <= 1) return null;

  return (
    <nav aria-label="Pagination" className={cn("flex items-center justify-center gap-sm", className)}>
      <IconButton icon={ChevronLeft} label="Previous page" disabled={page <= 1} onClick={() => onPageChange(page - 1)} />
      <span className="text-body-sm text-text-muted">
        Page {page} of {pageCount}
      </span>
      <IconButton icon={ChevronRight} label="Next page" disabled={page >= pageCount} onClick={() => onPageChange(page + 1)} />
    </nav>
  );
}
