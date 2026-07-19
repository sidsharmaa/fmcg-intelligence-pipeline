import { useEffect } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";

/** Route-level layout — every route renders inside this shell (docs/frontend/04.md §2). */
export function RootLayout() {
  const location = useLocation();

  // Focus the page title on navigation so screen reader users land on new content (07.md §20).
  useEffect(() => {
    const heading = document.querySelector<HTMLHeadingElement>("main h1");
    if (!heading) return;
    heading.setAttribute("tabindex", "-1");
    heading.focus();
  }, [location.pathname]);

  return (
    <AppLayout>
      <Outlet />
    </AppLayout>
  );
}
