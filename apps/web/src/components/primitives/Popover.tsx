import * as P from "@radix-ui/react-popover";
import type { ReactNode } from "react";

export function Popover({ trigger, children, align = "end" }: { trigger: ReactNode; children: ReactNode; align?: "start" | "end" }) {
  return (
    <P.Root>
      <P.Trigger asChild>{trigger}</P.Trigger>
      <P.Portal>
        <P.Content align={align} sideOffset={6} className="z-50 min-w-[160px] rounded-md border border-line bg-surface p-1 shadow-e2">{children}</P.Content>
      </P.Portal>
    </P.Root>
  );
}
export const PopoverClose = P.Close;
