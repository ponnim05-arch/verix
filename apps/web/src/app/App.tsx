import { useQuery } from "@tanstack/react-query";

async function fetchHealth(): Promise<{ status: string }> {
  const r = await fetch("/api/v1/health");
  if (!r.ok) throw new Error(`health ${r.status}`);
  return r.json();
}

/** P0 skeleton: sidebar + top bar only. Real shell arrives in P2. */
export function App() {
  const { data, isError } = useQuery({ queryKey: ["health"], queryFn: fetchHealth, retry: false });
  const label = isError ? "API unreachable" : data?.status === "ok" ? "API connected" : "Checking API";
  return (
    <div className="flex min-h-screen">
      <aside aria-label="Sidebar" className="w-56 p-4">verix</aside>
      <main className="flex-1">
        <header className="p-4"><span role="status">{label}</span></header>
      </main>
    </div>
  );
}
