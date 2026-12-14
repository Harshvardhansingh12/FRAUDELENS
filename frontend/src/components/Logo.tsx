import { ShieldCheck } from "lucide-react";
import { cn } from "@/utils/cn";

export function Logo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <div className={cn("inline-flex items-center gap-2.5", className)}>
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500/20 to-cyan-500/20 border border-emerald-500/40">
        <ShieldCheck className="h-5 w-5 text-emerald-400" />
      </div>
      {!compact && (
        <div className="flex flex-col">
          <span className="text-base font-bold tracking-tight text-text-primary leading-none">
            FraudLens <span className="text-emerald-400">AI</span>
          </span>
          <span className="text-[10px] font-medium uppercase tracking-widest text-text-muted mt-0.5">
            Scam Intelligence
          </span>
        </div>
      )}
    </div>
  );
}
