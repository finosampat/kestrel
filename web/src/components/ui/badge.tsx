import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded border px-2 py-0.5 text-[11px] font-semibold tracking-wide transition-colors",
  {
    variants: {
      variant: {
        default: "border-[#1E2B45] bg-[#162138] text-[#AAB7C4]",
        teal: "border-[#00D4AA]/40 bg-[#00D4AA]/10 text-[#00D4AA]",
        amber: "border-[#F0B44D]/50 bg-[#F0B44D]/15 text-[#F0B44D]",
        bullish: "border-[#16C784]/40 bg-[#16C784]/15 text-[#16C784]",
        bearish: "border-[#EA3943]/40 bg-[#EA3943]/15 text-[#EA3943]",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
