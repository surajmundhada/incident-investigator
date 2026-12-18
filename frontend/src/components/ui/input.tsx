// Adapted from shadcn/ui's MIT-licensed input registry. See THIRD_PARTY_NOTICES.
import type { ComponentProps } from "react";
import { cn } from "../../lib/utils";
export function Input({ className, type, ...props }: ComponentProps<"input">) {
  return (
    <input
      type={type}
      data-slot="input"
      className={cn(
        "ov:h-9 ov:w-full ov:min-w-0 ov:rounded-md ov:border ov:border-[var(--color-border)] ov:bg-white ov:px-3 ov:py-2 ov:text-sm ov:text-[color:var(--color-body)] ov:outline-none ov:placeholder:text-[color:var(--color-muted)] ov:focus-visible:border-[var(--color-accent)] ov:focus-visible:ring-2 ov:focus-visible:ring-[var(--color-accent)]/20 ov:disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}
