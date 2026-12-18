// Adapted from shadcn/ui's MIT-licensed button registry. See THIRD_PARTY_NOTICES.
import type { ComponentProps } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../../lib/utils";

const buttonVariants = cva(
  "ov:inline-flex ov:shrink-0 ov:items-center ov:justify-center ov:gap-2 ov:rounded-md ov:border ov:text-sm ov:font-medium ov:whitespace-nowrap ov:transition-colors ov:outline-none ov:focus-visible:ring-2 ov:focus-visible:ring-[var(--color-accent)] ov:focus-visible:ring-offset-2 ov:disabled:pointer-events-none ov:disabled:opacity-50",
  {
    variants: {
      variant: {
        default:
          "ov:border-[var(--color-accent)] ov:bg-[var(--color-accent)] ov:text-white ov:hover:bg-[#554cde]",
        outline:
          "ov:border-[var(--color-border)] ov:bg-white ov:text-[color:var(--color-body)] ov:hover:bg-[var(--color-page)]",
        ghost:
          "ov:border-transparent ov:bg-transparent ov:text-[color:var(--color-body)] ov:hover:bg-[var(--color-page)]",
        link: "ov:border-transparent ov:bg-transparent ov:text-[color:var(--color-accent)] ov:hover:underline",
      },
      size: {
        default: "ov:h-9 ov:px-4 ov:py-2",
        sm: "ov:h-8 ov:px-3 ov:py-1",
        icon: "ov:size-9 ov:p-0",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);
export function Button({
  className,
  variant,
  size,
  type = "button",
  ...props
}: ComponentProps<"button"> & VariantProps<typeof buttonVariants>) {
  return (
    <button
      type={type}
      data-slot="button"
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    />
  );
}
