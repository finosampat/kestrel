import React from "react";

export const KestrelLogo: React.FC = () => {
  return (
    <div className="flex items-center gap-2.5 select-none">
      {/* Minimalist geometric kestrel / bird-of-prey mark */}
      <svg
        width="28"
        height="28"
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-label="KESTREL geometric bird logo"
        className="shrink-0"
      >
        <rect
          x="1"
          y="1"
          width="30"
          height="30"
          rx="7"
          fill="#111A2E"
          stroke="#1E2B45"
          strokeWidth="1.5"
        />
        <path
          d="M6 19.5L15.5 9L26 11.5L18.5 16L23 23L14.5 18.5L6 19.5Z"
          fill="#00D4AA"
        />
        <path d="M15.5 9L18.5 16L14.5 18.5L15.5 9Z" fill="#0B1220" fillOpacity="0.45" />
      </svg>
      <div className="leading-tight">
        <div className="flex items-center gap-1.5">
          <span className="text-sm font-bold tracking-[0.18em] text-slate-100">KESTREL</span>
          <span className="text-[10px] font-medium uppercase tracking-wider text-[#AAB7C4]">
            by Patbots
          </span>
        </div>
        <p className="text-[10px] tracking-wide text-[#AAB7C4]/80">See what others miss</p>
      </div>
    </div>
  );
};
