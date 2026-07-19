import {
  SearchBar,
  FilterPanel,
  FilterChipGroup,
  MultiSelect,
  Select,
  type ActiveFilter,
  type MultiSelectOption,
} from "@/components/common";

export type DealSortOption = "newest" | "credibility" | "publisher" | "alphabetical";

const SORT_OPTIONS = [
  { value: "newest", label: "Newest" },
  { value: "credibility", label: "Highest Credibility" },
  { value: "publisher", label: "Publisher" },
  { value: "alphabetical", label: "Alphabetical" },
];

export interface DealFilterValues {
  dealType: string[];
  publisher: string[];
  credibility: string[];
  company: string[];
}

interface DealFiltersProps {
  search: string;
  onSearchChange: (value: string) => void;
  resultCount: number;
  sort: DealSortOption;
  onSortChange: (sort: DealSortOption) => void;
  filters: DealFilterValues;
  onFiltersChange: (filters: DealFilterValues) => void;
  dealTypeOptions: MultiSelectOption[];
  publisherOptions: MultiSelectOption[];
  companyOptions: MultiSelectOption[];
  activeFilterChips: ActiveFilter[];
  onRemoveFilterChip: (id: string) => void;
  onResetAll: () => void;
}

const CREDIBILITY_OPTIONS = [
  { value: "tier1", label: "Tier 1" },
  { value: "tier2", label: "Tier 2" },
  { value: "tier3", label: "Tier 3" },
];

/** Deal Intelligence Sections 2-3 — Search, sorting, and filters (04.md §41-42). */
export function DealFilters({
  search,
  onSearchChange,
  resultCount,
  sort,
  onSortChange,
  filters,
  onFiltersChange,
  dealTypeOptions,
  publisherOptions,
  companyOptions,
  activeFilterChips,
  onRemoveFilterChip,
  onResetAll,
}: DealFiltersProps) {
  return (
    <div className="flex flex-col gap-sm">
      <div className="flex flex-wrap items-center justify-between gap-sm">
        <SearchBar value={search} onChange={onSearchChange} placeholder="Search headline, company, publisher…" resultCount={resultCount} />
        <Select value={sort} onChange={(value) => onSortChange(value as DealSortOption)} options={SORT_OPTIONS} aria-label="Sort deals" className="w-48" />
      </div>
      <FilterPanel onReset={onResetAll}>
        <MultiSelect
          values={filters.dealType}
          onChange={(dealType) => onFiltersChange({ ...filters, dealType })}
          options={dealTypeOptions}
          placeholder="Deal type"
          className="w-44"
        />
        <MultiSelect
          values={filters.publisher}
          onChange={(publisher) => onFiltersChange({ ...filters, publisher })}
          options={publisherOptions}
          placeholder="Publisher"
          className="w-44"
        />
        <MultiSelect
          values={filters.credibility}
          onChange={(credibility) => onFiltersChange({ ...filters, credibility })}
          options={CREDIBILITY_OPTIONS}
          placeholder="Credibility"
          className="w-44"
        />
        {companyOptions.length > 0 && (
          <MultiSelect
            values={filters.company}
            onChange={(company) => onFiltersChange({ ...filters, company })}
            options={companyOptions}
            placeholder="Company"
            className="w-44"
          />
        )}
      </FilterPanel>
      <FilterChipGroup filters={activeFilterChips} onRemove={onRemoveFilterChip} onClearAll={onResetAll} />
    </div>
  );
}
