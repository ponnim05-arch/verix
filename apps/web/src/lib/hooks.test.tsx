import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import type { ReactNode } from "react";
import { server } from "@/mocks/node";
import { resetStore, summaries } from "@/mocks/data";
import { useDocuments } from "./hooks";

beforeEach(() => resetStore());

const wrapper = ({ children }: { children: ReactNode }) => (
  <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>{children}</QueryClientProvider>
);

describe("useDocuments", () => {
  it("keeps refreshing while a document is processing, then stops", async () => {
    const base = summaries()[0]!;
    let calls = 0;
    server.use(http.get("/api/v1/documents", () => {
      calls += 1;
      return HttpResponse.json([{ ...base, processing: calls < 3 }]);
    }));
    const { result } = renderHook(() => useDocuments({}), { wrapper });
    await waitFor(() => expect(result.current.data?.[0]?.processing).toBe(true));
    await waitFor(() => expect(result.current.data?.[0]?.processing).toBe(false), { timeout: 8000 });
    const settled = calls;
    await new Promise((r) => setTimeout(r, 2600));
    expect(calls).toBe(settled); // nothing is processing, so no more polling
  }, 20_000);
});
