import * as T from "@radix-ui/react-toast";
import { create } from "zustand";

interface ToastItem { id: number; title: string }
interface Store { items: ToastItem[]; push: (title: string) => void; dismiss: (id: number) => void }
let nextId = 1;
export const useToasts = create<Store>((set) => ({
  items: [],
  push: (title) => set((s) => ({ items: [...s.items, { id: nextId++, title }] })),
  dismiss: (id) => set((s) => ({ items: s.items.filter((i) => i.id !== id) })),
}));

/** Result messages repeat the verb: "Report downloaded". Auto-dismiss 5 s, pause on hover (Radix default). */
export function Toaster() {
  const { items, dismiss } = useToasts();
  return (
    <T.Provider duration={5000}>
      {items.map((i) => (
        <T.Root key={i.id} onOpenChange={(o) => !o && dismiss(i.id)}
          className="rounded-md border border-line bg-surface px-4 py-3 text-text shadow-e2">
          <T.Title>{i.title}</T.Title>
        </T.Root>
      ))}
      <T.Viewport className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2 outline-none" />
    </T.Provider>
  );
}
