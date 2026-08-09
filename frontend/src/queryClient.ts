/**
 * Shared React Query client. Defaults tuned for a learning app: don't refetch
 * on window focus (kids/parents switch tabs), retry network blips once, and
 * keep data fresh for a short window.
 */

import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 30_000,
    },
    mutations: {
      retry: 0,
    },
  },
});
