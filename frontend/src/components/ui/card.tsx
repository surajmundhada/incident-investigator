// Adapted from shadcn/ui's MIT-licensed card registry. See THIRD_PARTY_NOTICES.
import type { ComponentProps } from "react";
import { cn } from "../../lib/utils";
export function Card({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      data-slot="card"
      className={cn(
        "ov:rounded-lg ov:border ov:border-[var(--color-border)] ov:bg-white ov:text-[color:var(--color-body)] ov:shadow-[0_1px_2px_rgba(10,37,64,0.04)]",
        className,
      )}
      {...props}
    />
  );
}
