import { useEffect, useMemo, useState } from "react";
import { Award, Briefcase, Newspaper, CalendarDays } from "lucide-react";
import { SectionHeader, KPIGrid, MetricCard, ErrorCard, Pagination, DownloadPanel, type ActiveFilter } from "@/components/common";
import { DealGrid, DealFilters, type DealFilterValues, type DealSortOption } from "@/components/deals";
import { useDeals } from "@/hooks/useDeals";
import { useDownloads } from "@/hooks/useDownloads";
import { useDownload } from "@/hooks/useDownload";
import { getFriendlyError } from "@/api";
import { formatDate } from "@/utils/formatDate";
import type { CredibilityLabel } from "@/types/api";

const TIER_ORDER: Record<CredibilityLabel, number> = { tier1: 0, tier2: 1, tier3: 2 };
const PAGE_SIZE = 9;
const EMPTY_FILTERS: DealFilterValues = { dealType: [], publisher: [], credibility: [], company: [] };

/** The final intelligence output — only accepted deals ever appear (04.md §37-52). */
export function DealIntelligence() {
  const { data, isLoading, isError, error, refetch } = useDeals();
  const { data: downloads } = useDownloads();
  const downloadFile = useDownload();

  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<DealSortOption>("newest");
  const [filters, setFilters] = useState<DealFilterValues>(EMPTY_FILTERS);
  const [page, setPage] = useState(1);

  const deals = useMemo(() => data?.deals ?? [], [data]);

  const dealTypeOptions = useMemo(
    () => [...new Set(deals.map((deal) => deal.dealType))].sort().map((value) => ({ value, label: value })),
    [deals],
  );
  const publisherOptions = useMemo(
    () => [...new Set(deals.map((deal) => deal.publisher))].sort().map((value) => ({ value, label: value })),
    [deals],
  );
  const companyOptions = useMemo(
    () => [...new Set(deals.flatMap((deal) => deal.companies))].sort().map((value) => ({ value, label: value })),
    [deals],
  );

  const filteredSorted = useMemo(() => {
    const query = search.trim().toLowerCase();
    const filteredDeals = deals.filter((deal) => {
      const matchesQuery =
        query === "" ||
        deal.headline.toLowerCase().includes(query) ||
        deal.publisher.toLowerCase().includes(query) ||
        deal.summary.toLowerCase().includes(query) ||
        deal.companies.some((company) => company.toLowerCase().includes(query));
      const matchesType = filters.dealType.length === 0 || filters.dealType.includes(deal.dealType);
      const matchesPublisher = filters.publisher.length === 0 || filters.publisher.includes(deal.publisher);
      const matchesCredibility = filters.credibility.length === 0 || filters.credibility.includes(deal.credibilityLabel);
      const matchesCompany = filters.company.length === 0 || deal.companies.some((company) => filters.company.includes(company));
      return matchesQuery && matchesType && matchesPublisher && matchesCredibility && matchesCompany;
    });

    const sorted = [...filteredDeals];
    switch (sort) {
      case "newest":
        sorted.sort((a, b) => b.publicationDate.localeCompare(a.publicationDate));
        break;
      case "credibility":
        sorted.sort((a, b) => TIER_ORDER[a.credibilityLabel] - TIER_ORDER[b.credibilityLabel]);
        break;
      case "publisher":
        sorted.sort((a, b) => a.publisher.localeCompare(b.publisher));
        break;
      case "alphabetical":
        sorted.sort((a, b) => a.headline.localeCompare(b.headline));
        break;
    }
    return sorted;
  }, [deals, search, filters, sort]);

  useEffect(() => setPage(1), [search, filters, sort]);

  const pageCount = Math.max(1, Math.ceil(filteredSorted.length / PAGE_SIZE));
  const paged = filteredSorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const activeFilterChips: ActiveFilter[] = [
    ...filters.dealType.map((value) => ({ id: `dealType:${value}`, label: `Type: ${value}` })),
    ...filters.publisher.map((value) => ({ id: `publisher:${value}`, label: `Publisher: ${value}` })),
    ...filters.credibility.map((value) => ({ id: `credibility:${value}`, label: `Credibility: ${value}` })),
    ...filters.company.map((value) => ({ id: `company:${value}`, label: `Company: ${value}` })),
  ];

  function removeFilterChip(id: string) {
    const [kind, value] = id.split(":");
    setFilters((current) => ({
      ...current,
      [kind]: (current[kind as keyof DealFilterValues] as string[]).filter((item) => item !== value),
    }));
  }

  function resetAll() {
    setSearch("");
    setFilters(EMPTY_FILTERS);
  }

  return (
    <div>
      <div>
        <h1 className="text-page-title text-text-primary">Deal Intelligence</h1>
        <p className="mt-xs text-body text-text-muted">Executive-ready intelligence from the latest run.</p>
      </div>

      <div className="mt-lg flex flex-col gap-2xl">
        {isError ? (
          <ErrorCard {...getFriendlyError(error)} onRetry={() => refetch()} />
        ) : (
          <>
            <section>
              <SectionHeader title="Summary" />
              <KPIGrid className="mt-md">
                <MetricCard title="Total Deals" value={data?.summary.totalDeals ?? 0} icon={Briefcase} loading={isLoading} />
                <MetricCard
                  title="Average Credibility"
                  value={data ? `Tier ${data.summary.averageCredibility.toFixed(1)}` : "—"}
                  icon={Award}
                  loading={isLoading}
                />
                <MetricCard title="Top Publisher" value={data?.summary.topPublisher ?? "—"} icon={Newspaper} loading={isLoading} />
                <MetricCard title="Pipeline Date" value={data ? formatDate(data.summary.pipelineDate) : "—"} icon={CalendarDays} loading={isLoading} />
              </KPIGrid>
            </section>

            <section>
              <DealFilters
                search={search}
                onSearchChange={setSearch}
                resultCount={filteredSorted.length}
                sort={sort}
                onSortChange={setSort}
                filters={filters}
                onFiltersChange={setFilters}
                dealTypeOptions={dealTypeOptions}
                publisherOptions={publisherOptions}
                companyOptions={companyOptions}
                activeFilterChips={activeFilterChips}
                onRemoveFilterChip={removeFilterChip}
                onResetAll={resetAll}
              />
              <DealGrid deals={paged} loading={isLoading} onClearFilters={resetAll} className="mt-md" />
              <Pagination page={page} pageCount={pageCount} onPageChange={setPage} className="mt-lg" />
            </section>

            {downloads && downloads.files.length > 0 && (
              <section>
                <SectionHeader title="Downloads" />
                <DownloadPanel
                  files={downloads.files}
                  onDownload={downloadFile}
                  className="mt-md"
                />
              </section>
            )}
          </>
        )}
      </div>
    </div>
  );
}
