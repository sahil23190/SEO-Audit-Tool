"use client";

import Chart from "chart.js/auto";
import { useEffect, useRef } from "react";

interface ScoreChartProps {
  labels: string[];
  scores: number[];
}

export function ScoreChart({ labels, scores }: ScoreChartProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const chartRef = useRef<Chart | null>(null);

  useEffect(() => {
    if (!canvasRef.current) return;

    chartRef.current = new Chart(canvasRef.current, {
      type: "bar",
      data: {
        labels,
        datasets: [{ label: "Score", data: scores, backgroundColor: "#38bdf8", borderRadius: 6 }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: {
            beginAtZero: true,
            max: 100,
            ticks: { color: "#94a3b8" },
            grid: { color: "rgba(255,255,255,0.08)" },
          },
          x: {
            ticks: { color: "#94a3b8" },
            grid: { display: false },
          },
        },
      },
    });

    return () => chartRef.current?.destroy();
  }, [labels, scores]);

  return (
    <div className="h-56 w-full">
      <canvas ref={canvasRef} role="img" aria-label="SEO category scores chart" />
    </div>
  );
}
