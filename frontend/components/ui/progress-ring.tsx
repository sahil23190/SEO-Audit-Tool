export function ProgressRing({
  percent, size = 172, strokeWidth = 9, glow = true, color = "hsl(var(--primary))", children,
}: {
  percent: number;
  size?: number;
  strokeWidth?: number;
  glow?: boolean;
  color?: string;
  children?: React.ReactNode;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.min(Math.max(percent, 0), 100);
  const offset = circumference - (circumference * clamped) / 100;
  const center = size / 2;

  return (
    <div className="relative" style={{ width: size, height: size }}>
      {glow && (
        <div
          className="animate-ring-glow absolute rounded-full"
          style={{ inset: strokeWidth + 5, background: `radial-gradient(circle, color-mix(in srgb, ${color} 20%, transparent), transparent 70%)` }}
        />
      )}
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
        <circle cx={center} cy={center} r={radius} fill="none" stroke="hsl(var(--border))" strokeWidth={strokeWidth} />
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 0.5s ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">{children}</div>
    </div>
  );
}
