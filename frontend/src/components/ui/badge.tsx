import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/utils/cn";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium border",
  {
    variants: {
      variant: {
        default: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
        cyan: "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
        high: "bg-red-500/15 text-red-400 border-red-500/30",
        suspicious: "bg-amber-500/15 text-amber-400 border-amber-500/30",
        low: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
        neutral: "bg-slate-500/15 text-slate-300 border-slate-500/30",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
