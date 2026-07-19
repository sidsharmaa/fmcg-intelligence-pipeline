import { Navigate, Route, Routes } from "react-router-dom";
import { RootLayout } from "@/layouts/RootLayout";
import { Dashboard } from "@/pages/Dashboard";
import { PipelineExplorer } from "@/pages/PipelineExplorer";
import { DealIntelligence } from "@/pages/DealIntelligence";
import { Analytics } from "@/pages/Analytics";
import { Settings } from "@/pages/Settings";

// Fixed route structure per docs/frontend/01.md §7.
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<RootLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="pipeline" element={<PipelineExplorer />} />
        <Route path="deals" element={<DealIntelligence />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
