import { AppRoutes } from "@/routes";
import { BackendOffline } from "@/components/layout/BackendOffline";
import { Spinner } from "@/components/common";
import { useHealth } from "@/hooks/useHealth";

export default function App() {
  const { isLoading, isError, refetch } = useHealth();

  if (isError) {
    return <BackendOffline onRetry={() => refetch()} />;
  }

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner size={24} />
      </div>
    );
  }

  return (
    <div className="text-text-primary">
      <AppRoutes />
    </div>
  );
}
