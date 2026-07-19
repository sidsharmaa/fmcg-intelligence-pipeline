import { SearchInput } from "./SearchInput";
import { cn } from "@/utils/cn";

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  resultCount?: number;
  className?: string;
}

/** Appears above content, never inside filters (02.md §57). */
export function SearchBar({ value, onChange, placeholder, resultCount, className }: SearchBarProps) {
  return (
    <div className={cn("flex items-center gap-sm", className)}>
      <SearchInput value={value} onChange={onChange} placeholder={placeholder} className="max-w-sm" />
      {typeof resultCount === "number" && (
        <span className="text-caption text-text-muted">
          {resultCount} {resultCount === 1 ? "result" : "results"}
        </span>
      )}
    </div>
  );
}
