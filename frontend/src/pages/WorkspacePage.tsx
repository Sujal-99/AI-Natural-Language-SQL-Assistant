import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Award,
  ChevronDown,
  ChevronUp,
  Clock,
  Database,
  DollarSign,
  Download,
  Loader2,
  Package,
  Play,
  Search,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Table as TableIcon,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { AppShell } from "../components/AppShell";
import { ResultChart } from "../components/ResultChart";
import { ApiError, api } from "../services/api";
import type {
  AnalyticsQueryResult,
  DashboardSummary,
  DataSource,
  SchemaTables,
} from "../types";

const EXAMPLE_QUESTIONS = [
  "Which product generated the highest revenue?",
  "Show the top 5 products by revenue.",
  "What is the total revenue?",
  "Show monthly sales.",
  "Compare product sales.",
  "Which category generated the highest revenue?",
  "Which department had the highest sales last quarter?",
  "Show me employee salary from payroll",
];

const PAGE_SIZE = 8;

function formatCellDisplay(col: string, val: string | number | null): string {
  if (val === null || val === undefined) return "—";
  if (typeof val === "number") {
    const c = col.toLowerCase();
    if (
      c.includes("revenue") ||
      c.includes("sales") ||
      c.includes("amount") ||
      c.includes("spend") ||
      c.includes("price") ||
      c.includes("value")
    ) {
      return `$${val.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })}`;
    }
    return val.toLocaleString();
  }
  return String(val);
}

export default function WorkspacePage() {
  const [searchParams] = useSearchParams();
  const [dataSources, setDataSources] = useState<DataSource[]>([]);
  const [selectedSourceId, setSelectedSourceId] = useState<number>(1);
  const [schema, setSchema] = useState<SchemaTables>({});
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [summaryLoading, setSummaryLoading] = useState<boolean>(true);

  const [question, setQuestion] = useState<string>(
    searchParams.get("q") || "Show the top 5 products by revenue."
  );
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AnalyticsQueryResult | null>(null);
  const [errorBox, setErrorBox] = useState<{ code: string; message: string } | null>(null);
  const [sqlExpanded, setSqlExpanded] = useState(false);
  const [feedbackSent, setFeedbackSent] = useState<string | null>(null);
  const [feedbackComment, setFeedbackComment] = useState("");

  // Table search, sort, and pagination state
  const [tableSearch, setTableSearch] = useState("");
  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    api
      .getDataSources()
      .then((res) => {
        setDataSources(res.items);
        if (res.items.length > 0) {
          setSelectedSourceId(res.items[0].id);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedSourceId) return;
    setSummaryLoading(true);
    Promise.all([
      api.getSchema(selectedSourceId).then((res) => setSchema(res.tables)),
      api.getSummary(selectedSourceId).then((res) => setSummary(res)),
    ])
      .catch(() => {
        setSchema({});
        setSummary(null);
      })
      .finally(() => setSummaryLoading(false));
  }, [selectedSourceId]);

  useEffect(() => {
    const qParam = searchParams.get("q");
    if (qParam) {
      executeQuestion(qParam);
    }
  }, []);

  const executeQuestion = async (qText?: string) => {
    const activeQuestion = (qText ?? question).trim();
    if (!activeQuestion) return;
    if (qText !== undefined) setQuestion(qText);

    setLoading(true);
    setResult(null);
    setErrorBox(null);
    setSqlExpanded(false);
    setFeedbackSent(null);
    setFeedbackComment("");
    setTableSearch("");
    setSortCol(null);
    setCurrentPage(1);

    try {
      const data = await api.runQuery(activeQuestion, selectedSourceId);
      setResult(data);
    } catch (err) {
      setResult(null);
      if (err instanceof ApiError) {
        setErrorBox({ code: err.code, message: err.message });
      } else {
        setErrorBox({
          code: "NETWORK_ERROR",
          message: "Could not reach backend API. Verify FastAPI is running.",
        });
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    executeQuestion();
  };

  const handleFeedback = async (rating: "helpful" | "incorrect") => {
    if (!result?.query_id) return;
    try {
      await api.submitFeedback(result.query_id, rating, feedbackComment);
      setFeedbackSent(rating);
    } catch {
      // ignore non-critical feedback error
    }
  };

  const handleSort = (col: string) => {
    setCurrentPage(1);
    if (sortCol === col) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortCol(col);
      setSortDir("desc");
    }
  };

  const filteredAndSortedRows = useMemo(() => {
    if (!result?.rows) return [];
    const term = tableSearch.trim().toLowerCase();
    let list = result.rows;
    if (term) {
      list = list.filter((row) =>
        result.columns.some((col) =>
          String(row[col] ?? "").toLowerCase().includes(term)
        )
      );
    }
    if (sortCol) {
      list = [...list].sort((a, b) => {
        const av = a[sortCol];
        const bv = b[sortCol];
        if (av === null || av === undefined) return 1;
        if (bv === null || bv === undefined) return -1;
        if (typeof av === "number" && typeof bv === "number") {
          return sortDir === "asc" ? av - bv : bv - av;
        }
        return sortDir === "asc"
          ? String(av).localeCompare(String(bv))
          : String(bv).localeCompare(String(av));
      });
    }
    return list;
  }, [result, tableSearch, sortCol, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSortedRows.length / PAGE_SIZE));
  const safePage = Math.min(currentPage, totalPages);
  const pagedRows = filteredAndSortedRows.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE
  );

  const exportCsv = () => {
    if (!result || !result.columns.length) return;
    const escapeCsv = (v: unknown) => {
      const str = v === null || v === undefined ? "" : String(v);
      return `"${str.replace(/"/g, '""')}"`;
    };
    const header = result.columns.map(escapeCsv).join(",");
    const body = filteredAndSortedRows
      .map((row) => result.columns.map((c) => escapeCsv(row[c])).join(","))
      .join("\n");
    const blob = new Blob([`${header}\n${body}`], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `dlite-query-${result.query_id || "results"}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <AppShell>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {/* Top Dashboard Summary Cards (Live Database KPIs) */}
        <section aria-label="Database Summary KPIs" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white border-2 border-black rounded-2xl p-5 neo-shadow-4 flex items-start justify-between gap-3">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-black/70">
                Total Revenue
              </span>
              <div className="font-display text-2xl sm:text-3xl font-extrabold tracking-tighter mt-1">
                {summaryLoading
                  ? "..."
                  : summary
                  ? `$${summary.total_revenue.toLocaleString(undefined, {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })}`
                  : "—"}
              </div>
              <div className="text-[11px] font-bold mt-1 text-black/65">
                Live warehouse total
              </div>
            </div>
            <div className="w-11 h-11 bg-[#ffe17c] border-2 border-black rounded-xl flex items-center justify-center shrink-0">
              <DollarSign className="w-5 h-5 text-black" />
            </div>
          </div>

          <div className="bg-[#b7c6c2] border-2 border-black rounded-2xl p-5 neo-shadow-4 flex items-start justify-between gap-3">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-black/80">
                Total Products
              </span>
              <div className="font-display text-2xl sm:text-3xl font-extrabold tracking-tighter mt-1">
                {summaryLoading ? "..." : summary ? summary.total_products.toLocaleString() : "—"}
              </div>
              <div className="text-[11px] font-bold mt-1 text-black/75">
                Approved catalog SKUs
              </div>
            </div>
            <div className="w-11 h-11 bg-white border-2 border-black rounded-xl flex items-center justify-center shrink-0">
              <Package className="w-5 h-5 text-black" />
            </div>
          </div>

          <div className="bg-white border-2 border-black rounded-2xl p-5 neo-shadow-4 flex items-start justify-between gap-3">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-black/70">
                Total Units Sold
              </span>
              <div className="font-display text-2xl sm:text-3xl font-extrabold tracking-tighter mt-1">
                {summaryLoading ? "..." : summary ? summary.total_units_sold.toLocaleString() : "—"}
              </div>
              <div className="text-[11px] font-bold mt-1 text-black/65">
                Across all recorded orders
              </div>
            </div>
            <div className="w-11 h-11 bg-[#b7c6c2] border-2 border-black rounded-xl flex items-center justify-center shrink-0">
              <ShoppingBag className="w-5 h-5 text-black" />
            </div>
          </div>

          <div className="bg-[#171e19] text-white border-2 border-black rounded-2xl p-5 neo-shadow-4 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <span className="text-xs font-bold uppercase tracking-wider text-[#b7c6c2]">
                Top Performing Product
              </span>
              <div
                className="font-display text-xl sm:text-2xl font-extrabold tracking-tighter text-[#ffe17c] mt-1 truncate"
                title={summary?.top_product_name || ""}
              >
                {summaryLoading ? "..." : summary?.top_product_name || "—"}
              </div>
              <div className="text-[11px] font-bold mt-1 text-[#b7c6c2]">
                {summary && !summaryLoading
                  ? `$${summary.top_product_revenue.toLocaleString(undefined, {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })} revenue`
                  : "Top SKU by sales"}
              </div>
            </div>
            <div className="w-11 h-11 bg-[#ffe17c] border-2 border-black rounded-xl flex items-center justify-center shrink-0">
              <Award className="w-5 h-5 text-black" />
            </div>
          </div>
        </section>

        {/* Main Workspace Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Sidebar: Data Source & Approved Schema */}
          <aside className="lg:col-span-4 space-y-6">
            <div className="bg-white border-2 border-black rounded-2xl p-5 neo-shadow-4">
              <div className="flex items-center gap-2 mb-3">
                <Database className="w-5 h-5" />
                <h2 className="font-display text-xl font-extrabold tracking-tighter">
                  Data Source
                </h2>
              </div>

              <select
                value={selectedSourceId}
                onChange={(e) => setSelectedSourceId(Number(e.target.value))}
                className="w-full border-2 border-black rounded-xl px-3 py-2.5 font-bold text-sm bg-[#ffe17c]"
              >
                {dataSources.map((ds) => (
                  <option key={ds.id} value={ds.id}>
                    {ds.name} ({ds.db_type.toUpperCase()})
                  </option>
                ))}
              </select>

              <p className="text-xs font-medium text-black/75 mt-3">
                Only admin-approved tables below are exposed to the AI SQL
                generator and read-only executor.
              </p>
            </div>

            <div className="bg-[#171e19] text-white border-2 border-black rounded-2xl p-5 neo-shadow-4">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <TableIcon className="w-5 h-5 text-[#ffe17c]" />
                  <h2 className="font-display text-xl font-extrabold tracking-tighter">
                    Approved Schema
                  </h2>
                </div>
                <span className="text-xs font-bold bg-[#b7c6c2] text-black px-2 py-0.5 rounded-md border border-black">
                  {Object.keys(schema).length} tables
                </span>
              </div>

              <div className="space-y-3 max-h-[430px] overflow-y-auto pr-1">
                {Object.entries(schema).map(([tbl, cols]) => (
                  <div
                    key={tbl}
                    className="bg-[#272727] border-2 border-white/15 rounded-xl p-3"
                  >
                    <div className="font-display font-extrabold text-[#ffe17c] text-sm mb-1.5">
                      {tbl}
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {cols.map((col) => (
                        <span
                          key={col.name}
                          className="text-[11px] font-bold bg-[#171e19] text-[#b7c6c2] px-2 py-0.5 rounded border border-[#b7c6c2]/30"
                        >
                          {col.name}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </aside>

          {/* Right Main Column: Question Input & Results */}
          <section className="lg:col-span-8 space-y-6">
            {/* Question Box */}
            <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-8">
              <div className="flex items-center justify-between gap-3 mb-3">
                <span className="inline-flex items-center gap-1.5 bg-[#ffe17c] border-2 border-black rounded-full px-3 py-1 text-xs font-bold uppercase">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>AI Natural Language SQL Assistant</span>
                </span>
                <span className="inline-flex items-center gap-1 text-xs font-bold text-black/75">
                  <ShieldCheck className="w-4 h-4" />
                  Read-Only Validated
                </span>
              </div>

              <form onSubmit={handleSubmit} className="space-y-4">
                <textarea
                  rows={3}
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask a business question in simple English..."
                  className="w-full border-2 border-black rounded-xl p-4 font-medium text-base bg-white focus:outline-none focus:bg-[#ffe17c]/15"
                />

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="text-xs font-bold text-black/70">
                    Click any example below or type your own business question.
                  </div>
                  <button
                    type="submit"
                    disabled={loading || !question.trim()}
                    className="neo-btn-4 bg-black text-[#ffe17c] px-6 py-3 font-bold text-sm inline-flex items-center gap-2"
                  >
                    {loading ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Play className="w-4 h-4 fill-[#ffe17c]" />
                    )}
                    <span>
                      {loading ? "Generating & Validating SQL..." : "Run Analytics Query"}
                    </span>
                  </button>
                </div>
              </form>

              {/* Sample Prompts */}
              <div className="mt-5 pt-4 border-t-2 border-black/15">
                <div className="text-xs font-bold uppercase tracking-wider mb-2.5">
                  Example Questions
                </div>
                <div className="flex flex-wrap gap-2">
                  {EXAMPLE_QUESTIONS.map((q) => {
                    const isRestrictedProbe = q.toLowerCase().includes("payroll");
                    return (
                      <button
                        key={q}
                        type="button"
                        disabled={loading}
                        onClick={() => executeQuestion(q)}
                        className={`neo-btn-4 px-3 py-1.5 text-xs font-bold text-left ${
                          isRestrictedProbe
                            ? "bg-[#171e19] text-[#ffe17c]"
                            : "bg-[#b7c6c2] text-black"
                        }`}
                      >
                        {isRestrictedProbe ? "Security Test: " : ""}
                        {q}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Loading Indicator */}
            {loading && (
              <div className="bg-[#ffe17c] border-2 border-black rounded-2xl p-6 neo-shadow-4 flex items-center gap-4">
                <Loader2 className="w-6 h-6 animate-spin shrink-0" />
                <div>
                  <div className="font-display text-lg font-extrabold tracking-tighter">
                    Translating question into validated SQL...
                  </div>
                  <div className="text-xs font-bold text-black/75">
                    Checking schema allow-list and executing read-only query.
                  </div>
                </div>
              </div>
            )}

            {/* Error / Blocked SQL State */}
            {!loading && errorBox && (
              <div className="bg-[#171e19] text-white border-2 border-black rounded-2xl p-6 neo-shadow-8">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-[#ffe17c] text-black border-2 border-black rounded-xl flex items-center justify-center shrink-0">
                    <ShieldAlert className="w-5 h-5" />
                  </div>
                  <div>
                    <span className="inline-block bg-[#ffe17c] text-black text-xs font-bold px-2.5 py-0.5 rounded-md mb-1.5">
                      BLOCKED · {errorBox.code}
                    </span>
                    <h3 className="font-display text-xl font-extrabold tracking-tighter">
                      Query Blocked by Safety Policy
                    </h3>
                    <p className="text-sm text-[#b7c6c2] mt-1">{errorBox.message}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Clarification Needed State */}
            {!loading && result && result.status === "CLARIFICATION_NEEDED" && (
              <div className="bg-[#ffe17c] border-2 border-black rounded-2xl p-6 neo-shadow-4">
                <div className="flex items-start gap-3">
                  <AlertTriangle className="w-6 h-6 shrink-0 mt-0.5" />
                  <div>
                    <h3 className="font-display text-xl font-extrabold tracking-tighter">
                      Clarification Needed
                    </h3>
                    <p className="text-sm font-medium mt-1">
                      {result.clarification_needed}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Success Answer View */}
            {!loading && result && result.status === "SUCCESS" && (
              <div className="space-y-6">
                {/* Plain-Language Summary Card */}
                <div className="bg-[#b7c6c2] border-2 border-black rounded-2xl p-6 neo-shadow-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                    <span className="inline-block bg-white border-2 border-black rounded-full px-3 py-0.5 text-xs font-bold uppercase">
                      Verified Answer
                    </span>
                    <div className="flex items-center gap-3 text-xs font-bold">
                      <span className="inline-flex items-center gap-1 bg-white border-2 border-black rounded-lg px-2.5 py-1">
                        <Clock className="w-3.5 h-3.5" />
                        {result.duration_ms} ms
                      </span>
                      <span className="bg-black text-[#ffe17c] rounded-lg px-2.5 py-1">
                        {result.row_count} {result.row_count === 1 ? "row" : "rows"}
                      </span>
                    </div>
                  </div>
                  <p className="font-display text-2xl font-extrabold tracking-tighter text-black">
                    {result.answer}
                  </p>
                  {result.interpretation && (
                    <p className="text-xs font-bold text-black/80 mt-2">
                      Interpretation: {result.interpretation}
                    </p>
                  )}
                </div>

                {/* Chart Visualization */}
                {result.rows.length > 0 && result.chart?.x_key && result.chart?.y_key && (
                  <ResultChart
                    key={result.query_id}
                    columns={result.columns}
                    rows={filteredAndSortedRows.length > 0 ? filteredAndSortedRows : result.rows}
                    chart={result.chart}
                  />
                )}

                {/* Results Table with Search, Sort, Pagination, and CSV Export */}
                <div className="bg-white border-2 border-black rounded-2xl p-5 neo-shadow-4 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <h3 className="font-display text-xl font-extrabold tracking-tighter">
                        Results Table
                      </h3>
                      <span className="text-xs font-bold bg-[#ffe17c] border-2 border-black rounded-lg px-2.5 py-0.5">
                        {filteredAndSortedRows.length} of {result.row_count} rows
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <div className="flex items-center gap-2 border-2 border-black rounded-xl px-3 py-1.5 bg-white">
                        <Search className="w-3.5 h-3.5" />
                        <input
                          type="text"
                          value={tableSearch}
                          onChange={(e) => {
                            setTableSearch(e.target.value);
                            setCurrentPage(1);
                          }}
                          placeholder="Search table..."
                          className="text-xs font-medium w-36 sm:w-44 focus:outline-none"
                        />
                      </div>

                      <button
                        type="button"
                        onClick={exportCsv}
                        disabled={filteredAndSortedRows.length === 0}
                        className="neo-btn-4 bg-[#ffe17c] text-black px-3 py-1.5 text-xs font-bold inline-flex items-center gap-1.5"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>Export CSV</span>
                      </button>
                    </div>
                  </div>

                  {pagedRows.length === 0 ? (
                    <div className="p-8 text-center bg-[#f4f4f5] border-2 border-dashed border-gray-400 rounded-xl font-bold text-sm">
                      {result.rows.length === 0
                        ? "No data available for this query. Inspect the generated SQL below to verify filters."
                        : "No data available matching your table search filter."}
                    </div>
                  ) : (
                    <>
                      <div className="overflow-x-auto border-2 border-black rounded-xl">
                        <table className="w-full text-left border-collapse text-sm">
                          <thead className="bg-[#171e19] text-[#ffe17c]">
                            <tr>
                              {result.columns.map((col) => {
                                const isSorted = sortCol === col;
                                return (
                                  <th
                                    key={col}
                                    onClick={() => handleSort(col)}
                                    className="px-4 py-3 font-display font-extrabold uppercase text-xs tracking-wider border-b-2 border-black cursor-pointer select-none hover:bg-[#272727]"
                                  >
                                    <span className="inline-flex items-center gap-1.5">
                                      <span>{col.replace(/_/g, " ")}</span>
                                      {isSorted ? (
                                        sortDir === "asc" ? (
                                          <ArrowUp className="w-3.5 h-3.5" />
                                        ) : (
                                          <ArrowDown className="w-3.5 h-3.5" />
                                        )
                                      ) : (
                                        <ArrowUpDown className="w-3.5 h-3.5 opacity-60" />
                                      )}
                                    </span>
                                  </th>
                                );
                              })}
                            </tr>
                          </thead>
                          <tbody>
                            {pagedRows.map((row, rIdx) => (
                              <tr
                                key={rIdx}
                                className={rIdx % 2 === 0 ? "bg-white" : "bg-[#f4f4f5]"}
                              >
                                {result.columns.map((col) => (
                                  <td
                                    key={col}
                                    className="px-4 py-2.5 font-medium border-b border-black/15"
                                  >
                                    {formatCellDisplay(col, row[col])}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>

                      {totalPages > 1 && (
                        <div className="flex items-center justify-between text-xs font-bold pt-1">
                          <span>
                            Page {safePage} of {totalPages}
                          </span>
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              disabled={safePage <= 1}
                              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                              className="neo-btn-4 bg-white px-3 py-1"
                            >
                              Previous
                            </button>
                            <button
                              type="button"
                              disabled={safePage >= totalPages}
                              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                              className="neo-btn-4 bg-white px-3 py-1"
                            >
                              Next
                            </button>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>

                {/* Expandable View Generated SQL + Feedback */}
                <div className="bg-white border-2 border-black rounded-2xl p-5 neo-shadow-4 space-y-4">
                  <button
                    type="button"
                    onClick={() => setSqlExpanded((prev) => !prev)}
                    className="w-full flex items-center justify-between text-left"
                  >
                    <div>
                      <span className="text-xs font-bold uppercase tracking-wider bg-[#ffe17c] border-2 border-black rounded-md px-2 py-0.5 mr-2">
                        SQL Inspection
                      </span>
                      <span className="font-display text-lg font-extrabold tracking-tighter">
                        View Generated SQL
                      </span>
                    </div>
                    {sqlExpanded ? (
                      <ChevronUp className="w-5 h-5" />
                    ) : (
                      <ChevronDown className="w-5 h-5" />
                    )}
                  </button>

                  {sqlExpanded && (
                    <div className="space-y-3 pt-2">
                      <pre className="bg-[#171e19] text-[#ffe17c] border-2 border-black rounded-xl p-4 text-xs sm:text-sm overflow-x-auto font-mono leading-relaxed">
                        {result.sql}
                      </pre>
                      {result.assumptions && result.assumptions.length > 0 && (
                        <div className="bg-[#b7c6c2]/40 border-2 border-black rounded-xl p-3.5 text-xs font-bold space-y-1">
                          <div className="uppercase tracking-wider">
                            Assumptions Applied:
                          </div>
                          {result.assumptions.map((a, idx) => (
                            <div key={idx}>• {a}</div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Feedback Bar */}
                  <div className="pt-4 border-t-2 border-black/15 flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2 flex-1 min-w-[220px]">
                      <input
                        type="text"
                        value={feedbackComment}
                        onChange={(e) => setFeedbackComment(e.target.value)}
                        placeholder="Optional note on accuracy..."
                        className="flex-1 border-2 border-black rounded-xl px-3 py-1.5 text-xs font-medium"
                      />
                    </div>
                    <div className="flex items-center gap-2">
                      {feedbackSent ? (
                        <span className="text-xs font-bold bg-[#ffe17c] border-2 border-black rounded-lg px-3 py-1.5">
                          Thanks! Marked as {feedbackSent}.
                        </span>
                      ) : (
                        <>
                          <button
                            type="button"
                            onClick={() => handleFeedback("helpful")}
                            className="neo-btn-4 bg-white px-3 py-1.5 text-xs font-bold inline-flex items-center gap-1.5"
                          >
                            <ThumbsUp className="w-3.5 h-3.5" />
                            <span>Helpful</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleFeedback("incorrect")}
                            className="neo-btn-4 bg-white px-3 py-1.5 text-xs font-bold inline-flex items-center gap-1.5"
                          >
                            <ThumbsDown className="w-3.5 h-3.5" />
                            <span>Report Issue</span>
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>
      </div>
    </AppShell>
  );
}
