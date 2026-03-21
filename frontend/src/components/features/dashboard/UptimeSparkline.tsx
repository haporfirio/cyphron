import { ResponsiveContainer, LineChart, Line, Tooltip } from "recharts";
import type { SparklinePoint } from "@/types";

interface UptimeSparklineProps {
  data: SparklinePoint[];
}

export function UptimeSparkline({ data }: UptimeSparklineProps) {
  if (!data.length) {
    return (
      <div className="flex h-[40px] w-full items-center justify-center">
        <span className="text-xs text-[#94a3b8]">Aguardando primeiro check</span>
      </div>
    );
  }

  return (
    <div className="h-[40px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <Tooltip
            content={({ active, payload }) => {
              if (active && payload?.[0]) {
                const point = payload[0].payload as SparklinePoint;
                return (
                  <div className="rounded bg-[#1e293b] px-2 py-1 text-xs text-[#e2e8f0] shadow">
                    {point.time}: {point.ms}ms
                  </div>
                );
              }
              return null;
            }}
          />
          <Line
            type="monotone"
            dataKey="ms"
            stroke="#3b82f6"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: "#3b82f6" }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
