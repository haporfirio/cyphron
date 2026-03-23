import { ResponsiveContainer, LineChart, Line, Tooltip } from "recharts";
import type { LogVolumePoint } from "@/types";

interface LogVolumeSparklineProps {
  data: LogVolumePoint[];
}

export function LogVolumeSparkline({ data }: LogVolumeSparklineProps) {
  if (!data.length) {
    return (
      <div className="flex h-[40px] w-full items-center justify-center">
        <span className="text-xs text-[#94a3b8]">Sem dados de volume</span>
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
                const point = payload[0].payload as LogVolumePoint;
                return (
                  <div className="rounded bg-[#1e293b] px-2 py-1 text-xs text-[#e2e8f0] shadow">
                    {point.time}: {point.count} req/5min
                  </div>
                );
              }
              return null;
            }}
          />
          <Line
            type="monotone"
            dataKey="count"
            stroke="#0066FF"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: "#0066FF" }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
