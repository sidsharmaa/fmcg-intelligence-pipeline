import { Toaster as SonnerToaster } from "sonner";

/** Global notification host (02.md §67, 08.md §30) — mounted once at the app root. Trigger logic lands in Phase 11. */
export function Toaster() {
  return (
    <SonnerToaster
      position="top-right"
      richColors
      closeButton
      toastOptions={{
        classNames: {
          toast: "rounded-md border border-border bg-surface text-text-primary shadow-dropdown",
          title: "text-body-sm font-medium",
          description: "text-caption text-text-muted",
        },
      }}
    />
  );
}
