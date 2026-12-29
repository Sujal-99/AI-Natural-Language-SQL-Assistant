import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Clock, Search } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { useAuth } from "../hooks/useAuth";
import { api } from "../services/api";
import type { HistoryDetail, HistoryItem } from "../types";

export default function HistoryPage() {
  const { user } = useAuth();
  const canViewTeam = user?.role === "analyst" || user?.role === "admin";
  const [scope, setScope] = useState<"mine" | "team">("mine");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [selected, setSelected] = useState<HistoryDetail | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchHistory = () => {
    setLoading(true);
    api
      .getHistory({ scope, status: statusFilter, search })
      .then((res) => setItems(res.items))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchHistory();
  }, [scope, statusFilter]);

  const openDetail = async (id: number) => {
    const detail = await api.getHistoryDetail(id);
    setSelected(detail);
  };

  const badgeClass = (status: string) => {
    if (status === "SUCCESS") return "bg-[#ffe17c] text-black";
    if (status === "CLARIFICATION_NEEDED") return "bg-[#b7c6c2] text-black";
    return "bg-[#171e19] text-[#ffe17c]";
  };

  return (
    <AppShell>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-display text-3xl font-extrabold tracking-tighter">
              Query History
            </h1>
            <p className="text-sm font-medium text-black/75">
              Inspect past natural-language questions, generated SQL, and
              execution status.
            </p>
          </div>

          {canViewTeam && (
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setScope("mine")}
                className={`neo-btn-4 px-4 py-2 text-xs font-bold ${
                  scope === "mine" ? "bg-black text-[#ffe17c]" : "bg-white text-black"
                }`}
              >
                My Queries
              </button>
              <button
                type="button"
                onClick={() => setScope("team")}
                className={`neo-btn-4 px-4 py-2 text-xs font-bold ${
                  scope === "team" ? "bg-black text-[#ffe17c]" : "bg-white text-black"
                }`}
              >
                Team History ({user?.role})
              </button>
            </div>
          )}
        </div>

        {/* Filters */}
        <div className="bg-white border-2 border-black rounded-2xl p-4 neo-shadow-4 flex flex-wrap items-center gap-3">
          <div className="flex-1 min-w-[220px] flex items-center gap-2 border-2 border-black rounded-xl px-3 py-2">
            <Search className="w-4 h-4" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && fetchHistory()}
              placeholder="Search questions..."
              className="w-full text-sm font-medium focus:outline-none"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="border-2 border-black rounded-xl px-3 py-2 text-sm font-bold bg-[#ffe17c]"
          >
            <option value="">All Statuses</option>
            <option value="SUCCESS">SUCCESS</option>
            <option value="VALIDATION_FAILED">VALIDATION_FAILED</option>
            <option value="CLARIFICATION_NEEDED">CLARIFICATION_NEEDED</option>
          </select>

          <button
            type="button"
            onClick={fetchHistory}
            className="neo-btn-4 bg-black text-white px-4 py-2 text-sm font-bold"
          >
            Filter
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* List */}
          <div className="lg:col-span-7 space-y-3">
            {loading ? (
              <div className="bg-white border-2 border-black rounded-2xl p-8 text-center font-bold">
                Loading query history...
              </div>
            ) : items.length === 0 ? (
              <div className="bg-white border-2 border-black rounded-2xl p-8 text-center font-bold">
                No queries match your filter.
              </div>
            ) : (
              items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => openDetail(item.id)}
                  className={`w-full text-left bg-white border-2 border-black rounded-2xl p-4 neo-shadow-4 transition-transform hover:-translate-y-0.5 ${
                    selected?.id === item.id ? "ring-4 ring-black" : ""
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <span
                      className={`text-[11px] font-bold px-2.5 py-0.5 rounded-md border-2 border-black ${badgeClass(
                        item.status
                      )}`}
                    >
                      {item.status}
                    </span>
                    <div className="flex items-center gap-3 text-xs font-bold text-black/70">
                      {scope === "team" && <span>{item.user_name}</span>}
                      <span className="inline-flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5" />
                        {item.duration_ms}ms
                      </span>
                      <span>{item.row_count} rows</span>
                    </div>
                  </div>
                  <div className="font-display font-extrabold text-lg tracking-tighter">
                    {item.question}
                  </div>
                  <div className="text-xs font-medium text-black/70 mt-1">
                    {new Date(item.created_at).toLocaleString()}
                    {item.latest_feedback && (
                      <span className="ml-2 bg-[#b7c6c2] text-black px-2 py-0.5 rounded font-bold">
                        Feedback: {item.latest_feedback}
                      </span>
                    )}
                  </div>
                </button>
              ))
            )}
          </div>

          {/* Detail Panel */}
          <div className="lg:col-span-5">
            {selected ? (
              <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-8 space-y-4 sticky top-24">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase bg-[#b7c6c2] border-2 border-black rounded-lg px-2.5 py-0.5">
                    Query #{selected.id}
                  </span>
                  <Link
                    to={`/workspace?q=${encodeURIComponent(selected.question)}`}
                    className="neo-btn-4 bg-[#ffe17c] px-3 py-1.5 text-xs font-bold inline-flex items-center gap-1"
                  >
                    <span>Re-run</span>
                    <ArrowUpRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                <h2 className="font-display text-2xl font-extrabold tracking-tighter">
                  {selected.question}
                </h2>

                {selected.answer_summary && (
                  <p className="text-sm font-medium bg-[#f4f4f5] border-2 border-black rounded-xl p-3">
                    {selected.answer_summary}
                  </p>
                )}

                {selected.error_message && (
                  <p className="text-sm font-bold bg-[#171e19] text-[#ffe17c] border-2 border-black rounded-xl p-3">
                    {selected.error_message}
                  </p>
                )}

                {selected.generated_sql && (
                  <div>
                    <div className="text-xs font-bold uppercase tracking-wider mb-1.5">
                      Generated SQL
                    </div>
                    <pre className="bg-[#171e19] text-[#ffe17c] border-2 border-black rounded-xl p-3.5 text-xs overflow-x-auto font-mono">
                      {selected.generated_sql}
                    </pre>
                  </div>
                )}

                {selected.columns && selected.columns.length > 0 && selected.rows && selected.rows.length > 0 && (
                  <div>
                    <div className="text-xs font-bold uppercase tracking-wider mb-1.5">
                      Stored Result Preview ({selected.rows.length} rows)
                    </div>
                    <div className="overflow-x-auto border-2 border-black rounded-xl max-h-56">
                      <table className="w-full text-left border-collapse text-xs">
                        <thead className="bg-[#171e19] text-[#ffe17c]">
                          <tr>
                            {selected.columns.map((col) => (
                              <th key={col} className="px-3 py-2 font-display uppercase">
                                {col}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {selected.rows.slice(0, 10).map((row, rIdx) => (
                            <tr key={rIdx} className={rIdx % 2 === 0 ? "bg-white" : "bg-[#f4f4f5]"}>
                              {selected.columns.map((col) => (
                                <td key={col} className="px-3 py-1.5 border-b border-black/10 font-medium">
                                  {row[col] === null ? "—" : String(row[col])}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {selected.feedbacks.length > 0 && (
                  <div className="pt-2 border-t-2 border-black/15 space-y-2">
                    <div className="text-xs font-bold uppercase tracking-wider">
                      User Feedback
                    </div>
                    {selected.feedbacks.map((fb) => (
                      <div
                        key={fb.id}
                        className="text-xs bg-[#b7c6c2]/40 border-2 border-black rounded-lg p-2.5"
                      >
                        <span className="font-bold uppercase">{fb.rating}</span>
                        {fb.comment ? ` — ${fb.comment}` : ""}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-[#171e19] text-white border-2 border-black rounded-2xl p-8 text-center neo-shadow-4">
                <p className="font-display text-xl font-extrabold tracking-tighter text-[#ffe17c]">
                  Select a Query Record
                </p>
                <p className="text-xs text-[#b7c6c2] mt-2">
                  Click any entry on the left to inspect its SQL, answer summary,
                  and feedback.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
