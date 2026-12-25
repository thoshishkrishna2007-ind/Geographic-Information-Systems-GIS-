import React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg text-sm font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400/60 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary:
          "bg-gradient-to-r from-cyan-500 to-teal-500 text-slate-950 font-semibold hover:from-cyan-400 hover:to-teal-400 shadow-holo-sm",
        secondary:
          "border border-cyan-500/30 bg-cyan-500/10 text-cyan-200 hover:bg-cyan-500/20",
        ghost: "text-slate-300 hover:bg-slate-800/70 hover:text-cyan-200",
        danger:
          "border border-red-500/40 bg-red-500/15 text-red-200 hover:bg-red-500/25",
        violet:
          "border border-violet-500/40 bg-violet-500/15 text-violet-200 hover:bg-violet-500/25",
      },
      size: {
        sm: "h-8 px-3 text-xs",
        md: "h-9 px-4",
        lg: "h-11 px-5 text-sm",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    />
  )
);
Button.displayName = "Button";

export const Card: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({
  className,
  ...props
}) => <div className={cn("holo-card p-5", className)} {...props} />;

export const Badge: React.FC<
  React.HTMLAttributes<HTMLSpanElement> & { variant?: "cyan" | "demo" | "violet" | "neutral" }
> = ({ className, variant = "neutral", ...props }) => {
  const styles = {
    cyan: "border-cyan-400/35 bg-cyan-500/15 text-cyan-200",
    demo: "border-amber-400/40 bg-amber-500/15 text-amber-200",
    violet: "border-violet-400/40 bg-violet-500/15 text-violet-200",
    neutral: "border-slate-700 bg-slate-800/70 text-slate-300",
  }[variant];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide",
        styles,
        className
      )}
      {...props}
    />
  );
};

export const SectionHeader: React.FC<{
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}> = ({ title, subtitle, action }) => (
  <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 className="font-display text-2xl font-bold tracking-tight text-slate-50">
        {title}
      </h1>
      {subtitle && <p className="mt-1 text-sm text-slate-400">{subtitle}</p>}
    </div>
    {action && <div className="flex flex-wrap items-center gap-2">{action}</div>}
  </div>
);

export const DemoDataBanner: React.FC<{ countText?: string }> = ({ countText }) => (
  <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-400/30 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-200">
    <div className="flex items-center gap-2">
      <span className="inline-block h-2 w-2 rounded-full bg-amber-400 animate-pulse" />
      <span className="font-semibold tracking-wide uppercase">DEMO DATA ACTIVE</span>
      <span className="text-amber-100/85">
        {countText ||
          "Andhra Pradesh (Krishna–Godavari Basin) demonstration records are synthetic academic data and clearly labeled."}
      </span>
    </div>
  </div>
);
