import { SectionHeader, DownloadPanel, LoadingCard } from "@/components/common";
import { NewsletterPreviewCard } from "./NewsletterPreviewCard";
import { useDownloads } from "@/hooks/useDownloads";
import { useDownload } from "@/hooks/useDownload";
import type { NewsletterMetadata } from "@/types/dashboard";

interface NewsletterPreviewSectionProps {
  newsletter?: NewsletterMetadata;
  loading?: boolean;
}

/** Dashboard Section 4 (04.md §13) — preview only, never editable. */
export function NewsletterPreviewSection({ newsletter, loading }: NewsletterPreviewSectionProps) {
  const { data: downloads } = useDownloads();
  const downloadFile = useDownload();

  return (
    <section>
      <SectionHeader title="Newsletter Preview" />
      <div className="mt-md flex flex-col gap-sm">
        {loading || !newsletter ? (
          <LoadingCard lines={3} />
        ) : (
          <>
            <NewsletterPreviewCard newsletter={newsletter} />
            {downloads && downloads.files.length > 0 && (
              <DownloadPanel files={downloads.files} onDownload={downloadFile} />
            )}
          </>
        )}
      </div>
    </section>
  );
}
