// Adapted from shadcn/ui's MIT-licensed badge registry. See THIRD_PARTY_NOTICES.
import type { ComponentProps } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../../lib/utils";
const badgeVariants = cva(
  "ov:inline-flex ov:w-fit ov:shrink-0 ov:items-center ov:gap-1 ov:rounded-[999px] ov:border ov:px-2 ov:py-0.5 ov:text-xs ov:font-medium ov:whitespace-nowrap",
  {
    variants: {
      variant: {
        secondary: "ov:border-[#e3e8ee] ov:bg-[#f6f9fc] ov:text-[#697386]",
        success: "ov:border-transparent ov:bg-[#d7f7c2] ov:text-[#0b6e2b]",
        warning: "ov:border-transparent ov:bg-[#cfd7ff] ov:text-[#3b32c4]",
        destructive: "ov:border-transparent ov:bg-[#ffd7d7] ov:text-[#a31b1b]",
      },
    },
    defaultVariants: { variant: "secondary" },
  },
);
export function Badge({
  className,
  variant,
  ...props
}: ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return (
    <span
      data-slot="badge"
      className={cn(badgeVariants({ variant }), className)}
      {...props}
    />
  );
}
