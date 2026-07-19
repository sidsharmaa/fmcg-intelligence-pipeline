import { FileText, FileSpreadsheet, Presentation, FileJson, Download, type LucideIcon } from "lucide-react";
import { Button } from "./Button";
import type { DownloadItem } from "@/types/dashboard";
import { cn } from "@/utils/cn";

const FORMAT_ICON: Record<string, LucideIcon> = {
  docx: FileText,
  pptx: Presentation,
  xlsx: FileSpreadsheet,
  csv: FileSpreadsheet,
  json: FileJson,
};

const FORMAT_LABEL: Record<string, string> = {
  docx: "Word",
  pptx: "PowerPoint",
  xlsx: "Excel",
  csv: "CSV",
  json: "JSON",
};

interface DownloadPanelProps {
  files: DownloadItem[];
  onDownload: (file: DownloadItem) => void;
  className?: string;
}

/** Centralizes exports — DOCX/PPTX/Excel/CSV in Version 1 (03.md §62). */
export function DownloadPanel({ files, onDownload, className }: DownloadPanelProps) {
  return (
    <div className={cn("flex flex-wrap gap-sm", className)}>
      {files.map((file) => {
        const FormatIcon = FORMAT_ICON[file.format] ?? Download;
        return (
          <Button
            key={file.format}
            variant="secondary"
            size="sm"
            leftIcon={FormatIcon}
            disabled={!file.available}
            onClick={() => onDownload(file)}
          >
            {FORMAT_LABEL[file.format] ?? file.format.toUpperCase()}
          </Button>
        );
      })}
    </div>
  );
}
