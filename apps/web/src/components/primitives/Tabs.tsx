import * as T from "@radix-ui/react-tabs";
import type { ReactNode } from "react";

export function Tabs({ value, onValueChange, tabs, children }: { value: string; onValueChange: (v: string) => void; tabs: { value: string; label: string }[]; children?: ReactNode }) {
  return (
    <T.Root value={value} onValueChange={onValueChange}>
      <T.List className="flex gap-4 border-b border-line">
        {tabs.map((t) => (
          <T.Trigger key={t.value} value={t.value}
            className="-mb-px h-10 border-b-2 border-transparent px-1 font-semibold text-text-3 data-[state=active]:border-blue-600 data-[state=active]:text-text">
            {t.label}
          </T.Trigger>
        ))}
      </T.List>
      {children}
    </T.Root>
  );
}
export const TabContent = T.Content;
