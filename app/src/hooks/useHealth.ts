import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getHealth } from "@/api";
import { useBackendStore } from "@/store/backendStore";

/** Backend connectivity — cache duration per 06.md §30 (30s), polled per §32. */
export function useHealth() {
  const query = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
    staleTime: 30_000,
    refetchInterval: 30_000,
  });

  const setOnline = useBackendStore((state) => state.setOnline);
  const setVersion = useBackendStore((state) => state.setVersion);

  useEffect(() => {
    if (query.isSuccess) {
      setOnline(true);
      setVersion(query.data.backendVersion);
    } else if (query.isError) {
      setOnline(false);
    }
  }, [query.isSuccess, query.isError, query.data, setOnline, setVersion]);

  return query;
}
