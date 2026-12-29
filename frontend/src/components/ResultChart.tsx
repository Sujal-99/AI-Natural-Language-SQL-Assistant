import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  Legend,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { ChartMetadata } from "../types";

const NEO_COLORS = ["#ffe17c", "#171e19", "#b7c6c2", "#ffbc2e", "#52665f", "#272727"];

interface Props {
  columns: string[];
  rows: Record<string, string | number | null>[];
  chart: ChartMetadata;
}

function isCurrencyKey(key: string): boolean {
  const k = key.toLowerCase();
  return k.includes("revenue") || k.includes("sales") || k.includes("amount") || k.includes("spend") || k.includes("value");
}

function formatMetric(value: number, key: string): string {
  if (isCurrencyKey(key)) {
    return `$${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
  return value.toLocaleString();
}

export function ResultChart({ columns, rows, chart }: Props) {
  const numericColumns = columns.filter(
    (c) => c !== chart.x_key && rows.length > 0 && typeof rows[0]?.[c] === "number"
  );

  const [chartType, setChartType] = useState<"bar" | "line" | "pie">(
    chart.recommended === "line" || chart.recommended === "pie" ? chart.recommended : "bar"
  );
  const [activeYKey, setActiveYKey] = useState<string>(chart.y_key);

  // Sync active chart mode and metric when a new query finishes
  useEffect(() => {
    setChartType(
      chart.recommended === "line" || chart.recommended === "pie" ? chart.recommended : "bar"
    );
    setActiveYKey(chart.y_key);
  }, [chart.recommended, chart.x_key, chart.y_key]);

  if (!rows.length || !chart.x_key || !activeYKey) {
    return (
      <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 text-center font-bold text-sm">
        No data available
      </div>
    );
  }

  // Ensure string label on x_key and exact numeric metric from SQL results on activeYKey
  const xLabel = chart.x_key.replace(/_/g, " ");
  const yLabel = activeYKey.replace(/_/g, " ");

  const data = rows.map((r) => ({
    ...r,
    [chart.x_key]: String(r[chart.x_key] ?? "—"),
    [activeYKey]: Number(r[activeYKey] ?? 0),
  }));

  const tooltipStyle = {
    backgroundColor: "#ffffff",
    border: "2px solid #000000",
    borderRadius: "10px",
    boxShadow: "4px 4px 0px #000000",
    fontWeight: 700,
    fontSize: "12px",
  };

  return (
    <div className="bg-white border-2 border-black rounded-2xl p-5 neo-shadow-4">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <span className="inline-block text-xs font-bold uppercase tracking-wider bg-[#b7c6c2] border-2 border-black rounded-lg px-2.5 py-0.5 mb-1">
            Data Visualization
          </span>
          <h3 className="font-display text-xl font-extrabold tracking-tighter capitalize">
            {yLabel} by {xLabel}
          </h3>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {numericColumns.length > 1 && (
            <select
              aria-label="Chart Metric"
              value={activeYKey}
              onChange={(e) => setActiveYKey(e.target.value)}
              className="border-2 border-black rounded-xl px-3 py-1.5 text-xs font-bold bg-[#ffe17c]"
            >
              {numericColumns.map((col) => (
                <option key={col} value={col}>
                  {col.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          )}
          {(["bar", "line", "pie"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setChartType(mode)}
              className={`neo-btn-4 px-3.5 py-1.5 text-xs font-bold uppercase ${
                chartType === mode ? "bg-black text-[#ffe17c]" : "bg-white text-black"
              }`}
            >
              {mode} Chart
            </button>
          ))}
        </div>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {chartType === "bar" ? (
            <BarChart data={data} margin={{ top: 12, right: 20, left: 16, bottom: 28 }}>
              <CartesianGrid strokeDasharray="4 4" stroke="#00000022" />
              <XAxis
                dataKey={chart.x_key}
                tick={{ fill: "#000", fontSize: 11, fontWeight: 700 }}
                label={{ value: xLabel.toUpperCase(), position: "insideBottom", offset: -16, fill: "#000", fontSize: 11, fontWeight: 800 }}
              />
              <YAxis
                tick={{ fill: "#000", fontSize: 11, fontWeight: 700 }}
                tickFormatter={(v) => (isCurrencyKey(activeYKey) ? `$${Number(v).toLocaleString()}` : Number(v).toLocaleString())}
                width={76}
              />
              <Tooltip
                contentStyle={tooltipStyle}
                formatter={(val) => [formatMetric(Number(val ?? 0), activeYKey), yLabel]}
              />
              <Bar dataKey={activeYKey} name={yLabel} fill="#ffe17c" stroke="#000000" strokeWidth={2} radius={[4, 4, 0, 0]} />
            </BarChart>
          ) : chartType === "line" ? (
            <LineChart data={data} margin={{ top: 12, right: 20, left: 16, bottom: 28 }}>
              <CartesianGrid strokeDasharray="4 4" stroke="#00000022" />
              <XAxis
                dataKey={chart.x_key}
                tick={{ fill: "#000", fontSize: 11, fontWeight: 700 }}
                label={{ value: xLabel.toUpperCase(), position: "insideBottom", offset: -16, fill: "#000", fontSize: 11, fontWeight: 800 }}
              />
              <YAxis
                tick={{ fill: "#000", fontSize: 11, fontWeight: 700 }}
                tickFormatter={(v) => (isCurrencyKey(activeYKey) ? `$${Number(v).toLocaleString()}` : Number(v).toLocaleString())}
                width={76}
              />
              <Tooltip
                contentStyle={tooltipStyle}
                formatter={(val) => [formatMetric(Number(val ?? 0), activeYKey), yLabel]}
              />
              <Line
                type="monotone"
                dataKey={activeYKey}
                name={yLabel}
                stroke="#171e19"
                strokeWidth={3}
                dot={{ fill: "#ffe17c", stroke: "#000000", strokeWidth: 2, r: 5 }}
                activeDot={{ r: 7, fill: "#ffbc2e", stroke: "#000000", strokeWidth: 2 }}
              />
            </LineChart>
          ) : (
            <PieChart>
              <Tooltip
                contentStyle={tooltipStyle}
                formatter={(val) => [formatMetric(Number(val ?? 0), activeYKey), yLabel]}
              />
              <Legend wrapperStyle={{ fontSize: "12px", fontWeight: 700 }} />
              <Pie
                data={data}
                dataKey={activeYKey}
                nameKey={chart.x_key}
                cx="50%"
                cy="46%"
                outerRadius={95}
                stroke="#000000"
                strokeWidth={2}
                label={(entry) => `${entry.name}: ${formatMetric(Number(entry.value ?? 0), activeYKey)}`}
              >
                {data.map((_, idx) => (
                  <Cell key={idx} fill={NEO_COLORS[idx % NEO_COLORS.length]} />
                ))}
              </Pie>
            </PieChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
