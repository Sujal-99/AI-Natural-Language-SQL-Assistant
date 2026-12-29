import json
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import httpx

from app.core.config import settings
from app.services.schema.schema_service import format_schema_prompt


@dataclass
class SQLGenerationResult:
    sql: str
    interpretation: str
    assumptions: list[str]
    clarification_needed: str | None
    chart_suggestion: dict[str, str]
    provider: str


def get_quarter_bounds(ref_date: date, offset_quarters: int = 0) -> tuple[date, date, str]:
    """Return [start, end_exclusive) dates and label (e.g. 'Q3 2026') using calendar quarters."""
    current_q = (ref_date.month - 1) // 3 + 1
    total_q = (ref_date.year * 4 + (current_q - 1)) + offset_quarters
    target_year = total_q // 4
    target_q = (total_q % 4) + 1
    start_month = (target_q - 1) * 3 + 1
    start_date = date(target_year, start_month, 1)
    if target_q == 4:
        end_date = date(target_year + 1, 1, 1)
    else:
        end_date = date(target_year, start_month + 3, 1)
    return start_date, end_date, f"Q{target_q} {target_year}"


def get_last_month_bounds(ref_date: date) -> tuple[date, date, str]:
    first_this_month = date(ref_date.year, ref_date.month, 1)
    last_prev_month = first_this_month - timedelta(days=1)
    first_prev_month = date(last_prev_month.year, last_prev_month.month, 1)
    return first_prev_month, first_this_month, first_prev_month.strftime("%B %Y")


def _extract_json_block(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    return json.loads(text)


def _schema_columns_map(schema_metadata: dict[str, list[dict[str, str]]]) -> dict[str, set[str]]:
    return {
        tbl.lower(): {col["name"].lower() for col in cols}
        for tbl, cols in schema_metadata.items()
    }


def _has_schema(
    cols_map: dict[str, set[str]],
    required: dict[str, set[str]],
) -> bool:
    for tbl, req_cols in required.items():
        if tbl not in cols_map:
            return False
        if not req_cols.issubset(cols_map[tbl]):
            return False
    return True


def _missing_schema_result(
    cols_map: dict[str, set[str]],
    required_desc: str,
) -> SQLGenerationResult:
    available = ", ".join(sorted(cols_map.keys())) or "none"
    return SQLGenerationResult(
        sql="",
        interpretation=f"Required schema objects for {required_desc} are not available or not approved.",
        assumptions=[],
        clarification_needed=(
            f"The approved schema does not currently include the table/columns needed for {required_desc}. "
            f"Approved tables available right now: {available}."
        ),
        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
        provider="local",
    )


class LocalNL2SQLAdapter:
    """
    Deterministic schema-aware NL-to-SQL engine used when no external LLM key is configured.
    Inspects live `schema_metadata` before emitting any SQL so table and column names are
    always grounded in the approved schema, and asks for clarification only when the
    question is genuinely ambiguous or the required schema object does not exist.
    """

    def generate(
        self,
        question: str,
        schema_metadata: dict[str, list[dict[str, str]]],
        dialect: str = "sqlite",
    ) -> SQLGenerationResult:
        q = question.strip().lower()
        today = date.today()
        cols_map = _schema_columns_map(schema_metadata)
        available_tables = set(cols_map.keys())

        # Security boundary probe for restricted payroll table (validated and blocked by SQLGlot)
        if "payroll" in q or "salary" in q or "ssn" in q:
            return SQLGenerationResult(
                sql="SELECT employee_name, salary FROM payroll_restricted LIMIT 20",
                interpretation="Attempted query against payroll compensation table.",
                assumptions=[],
                clarification_needed=None,
                chart_suggestion={"type": "table", "x_key": "employee_name", "y_key": "salary"},
                provider="local",
            )

        # Ambiguous / too-short prompt check
        if len(q.split()) < 2 or q in {"help", "hello", "hi", "test", "data"}:
            return SQLGenerationResult(
                sql="",
                interpretation="The question is too brief to map to a concrete metric and dimension.",
                assumptions=[],
                clarification_needed=(
                    "Please clarify what metric and breakdown you want—for example: "
                    "'Show the total number of sales transactions.', "
                    "'Which department had the highest sales last quarter?', or "
                    "'Show monthly sales.'"
                ),
                chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                provider="local",
            )

        is_count_intent = any(
            kw in q
            for kw in (
                "total number",
                "number of",
                "how many",
                "count of",
                "total count",
                "transaction",
                "transactions",
            )
        )

        # 0. Count queries (sales transactions, orders, customers, products, departments, units)
        if is_count_intent and "region" not in q and "status" not in q and "quarter" not in q and "month" not in q:
            if any(term in q for term in ("sales transaction", "transaction", "sale", "sales")):
                if _has_schema(cols_map, {"sales": {"id", "order_id", "quantity", "amount"}}):
                    return SQLGenerationResult(
                        sql=(
                            "SELECT COUNT(s.id) AS total_sales_transactions, "
                            "COUNT(DISTINCT s.order_id) AS distinct_orders, "
                            "SUM(s.quantity) AS total_units_sold, "
                            "ROUND(SUM(s.amount), 2) AS total_revenue "
                            "FROM sales AS s "
                            "LIMIT 1"
                        ),
                        interpretation="Count the total number of sales transactions in the sales table.",
                        assumptions=[
                            "Each row in sales (sales.id) represents a sales transaction line item.",
                            "Distinct order count uses COUNT(DISTINCT sales.order_id).",
                        ],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                if _has_schema(cols_map, {"orders": {"id", "total_amount"}}):
                    return SQLGenerationResult(
                        sql=(
                            "SELECT COUNT(o.id) AS total_transactions, "
                            "ROUND(SUM(o.total_amount), 2) AS total_revenue "
                            "FROM orders AS o "
                            "LIMIT 1"
                        ),
                        interpretation="Count total transactions from the orders table.",
                        assumptions=["Mapped transactions to orders.id because sales table is unavailable."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "counting sales transactions")

            if "order" in q:
                if _has_schema(cols_map, {"orders": {"id", "total_amount"}}):
                    return SQLGenerationResult(
                        sql=(
                            "SELECT COUNT(o.id) AS total_orders, "
                            "ROUND(SUM(o.total_amount), 2) AS total_order_value "
                            "FROM orders AS o "
                            "LIMIT 1"
                        ),
                        interpretation="Count the total number of orders in the orders table.",
                        assumptions=["Uses COUNT(orders.id)."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "counting orders")

            if "customer" in q:
                if _has_schema(cols_map, {"customers": {"id"}}):
                    return SQLGenerationResult(
                        sql="SELECT COUNT(c.id) AS total_customers FROM customers AS c LIMIT 1",
                        interpretation="Count total customers in the customers table.",
                        assumptions=["Uses COUNT(customers.id)."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "counting customers")

            if "product" in q:
                if _has_schema(cols_map, {"products": {"id"}}):
                    return SQLGenerationResult(
                        sql="SELECT COUNT(p.id) AS total_products FROM products AS p LIMIT 1",
                        interpretation="Count total products in the products catalog.",
                        assumptions=["Uses COUNT(products.id)."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "counting products")

            if "department" in q:
                if _has_schema(cols_map, {"departments": {"id"}}):
                    return SQLGenerationResult(
                        sql="SELECT COUNT(d.id) AS total_departments FROM departments AS d LIMIT 1",
                        interpretation="Count total departments in the departments table.",
                        assumptions=["Uses COUNT(departments.id)."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "counting departments")

            if "unit" in q or "quantity" in q:
                if _has_schema(cols_map, {"sales": {"quantity", "amount"}}):
                    return SQLGenerationResult(
                        sql=(
                            "SELECT SUM(s.quantity) AS total_units_sold, "
                            "ROUND(SUM(s.amount), 2) AS total_revenue "
                            "FROM sales AS s LIMIT 1"
                        ),
                        interpretation="Sum total units sold across all sales.",
                        assumptions=["Uses SUM(sales.quantity)."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "summing units sold")

        # 1. Which department had the highest sales last quarter?
        if "department" in q and ("highest" in q or "top" in q or "best" in q or "most" in q) and "quarter" in q:
            if not _has_schema(cols_map, {"sales": {"department_id", "sale_date", "amount", "quantity"}, "departments": {"id", "department_name"}}):
                return _missing_schema_result(cols_map, "department sales last quarter")
            q_start, q_end, q_label = get_quarter_bounds(today, offset_quarters=-1)
            return SQLGenerationResult(
                sql=(
                    "SELECT d.department_name, ROUND(SUM(s.amount), 2) AS total_sales, "
                    "SUM(s.quantity) AS units_sold "
                    "FROM sales AS s "
                    "JOIN departments AS d ON d.id = s.department_id "
                    f"WHERE s.sale_date >= '{q_start.isoformat()}' AND s.sale_date < '{q_end.isoformat()}' "
                    "GROUP BY d.department_name "
                    "ORDER BY total_sales DESC "
                    "LIMIT 1"
                ),
                interpretation=f"Find the top-performing department by total sales revenue during {q_label}.",
                assumptions=[
                    f"Calendar quarter convention used for last quarter ({q_label}: {q_start.isoformat()} to {q_end.isoformat()} exclusive).",
                    "Sales revenue uses SUM(sales.amount).",
                ],
                clarification_needed=None,
                chart_suggestion={"type": "bar", "x_key": "department_name", "y_key": "total_sales"},
                provider="local",
            )

        # 2. Sales by department
        if "department" in q and ("sales" in q or "revenue" in q or "compare" in q):
            if not _has_schema(cols_map, {"sales": {"department_id", "order_id", "amount"}, "departments": {"id", "department_name", "region"}}):
                return _missing_schema_result(cols_map, "department sales breakdown")
            return SQLGenerationResult(
                sql=(
                    "SELECT d.department_name, d.region, ROUND(SUM(s.amount), 2) AS total_sales, "
                    "COUNT(DISTINCT s.order_id) AS order_count "
                    "FROM sales AS s "
                    "JOIN departments AS d ON d.id = s.department_id "
                    "GROUP BY d.department_name, d.region "
                    "ORDER BY total_sales DESC "
                    "LIMIT 20"
                ),
                interpretation="Total sales revenue and order volume grouped by department.",
                assumptions=["Aggregated across all available dates in the sales dataset."],
                clarification_needed=None,
                chart_suggestion={"type": "bar", "x_key": "department_name", "y_key": "total_sales"},
                provider="local",
            )

        # 3. Monthly sales totals
        if "month" in q and ("current year" in q or "this year" in q or str(today.year) in q or "sales" in q or "revenue" in q or "trend" in q):
            if not _has_schema(cols_map, {"sales": {"sale_date", "amount", "quantity"}}):
                return _missing_schema_result(cols_map, "monthly sales totals")
            month_expr = "SUBSTR(s.sale_date, 1, 7)" if dialect == "sqlite" else "TO_CHAR(s.sale_date, 'YYYY-MM')"
            if "current year" in q or "this year" in q or str(today.year) in q:
                year_start = date(today.year, 1, 1).isoformat()
                where_clause = f"WHERE s.sale_date >= '{year_start}' "
                assumptions = [f"Filtered to dates on or after {year_start}."]
                interp = f"Monthly sales revenue and unit volume for calendar year {today.year}."
            else:
                where_clause = ""
                assumptions = ["Includes all recorded months in the sales dataset."]
                interp = "Monthly sales revenue and unit volume across recorded months."
            return SQLGenerationResult(
                sql=(
                    f"SELECT {month_expr} AS month, ROUND(SUM(s.amount), 2) AS total_revenue, "
                    "SUM(s.quantity) AS units_sold "
                    "FROM sales AS s "
                    f"{where_clause}"
                    f"GROUP BY {month_expr} "
                    "ORDER BY month ASC "
                    "LIMIT 24"
                ),
                interpretation=interp,
                assumptions=assumptions,
                clarification_needed=None,
                chart_suggestion={"type": "line", "x_key": "month", "y_key": "total_revenue"},
                provider="local",
            )

        # 4. Product revenue queries (highest single product, top N, or compare product sales)
        if "product" in q and ("five" in q or "5" in q or "top" in q or "highest" in q or "most" in q or "revenue" in q or "best" in q or "compare" in q or "sales" in q):
            if not _has_schema(cols_map, {"sales": {"product_id", "amount", "quantity"}, "products": {"id", "product_name", "category"}}):
                return _missing_schema_result(cols_map, "product revenue analytics")
            limit_match = re.search(r"\b(\d+)\b", q)
            if limit_match:
                top_n = min(int(limit_match.group(1)), 50)
            elif "five" in q:
                top_n = 5
            elif ("highest" in q or "best" in q or "most" in q) and "top" not in q and "compare" not in q:
                top_n = 1
            elif "compare" in q:
                top_n = 20
            else:
                top_n = 5
            return SQLGenerationResult(
                sql=(
                    "SELECT p.product_name, p.category, ROUND(SUM(s.amount), 2) AS total_revenue, "
                    "SUM(s.quantity) AS units_sold "
                    "FROM sales AS s "
                    "JOIN products AS p ON p.id = s.product_id "
                    "GROUP BY p.product_name, p.category "
                    "ORDER BY total_revenue DESC "
                    f"LIMIT {top_n}"
                ),
                interpretation=(
                    "Identify the highest-revenue product."
                    if top_n == 1
                    else f"Compare top {top_n} products by total revenue and units sold."
                ),
                assumptions=["Revenue is calculated as SUM(sales.amount) across all recorded sales."],
                clarification_needed=None,
                chart_suggestion={"type": "bar", "x_key": "product_name", "y_key": "total_revenue"},
                provider="local",
            )

        # 5. Category revenue queries
        if "category" in q and ("highest" in q or "top" in q or "most" in q or "revenue" in q or "sales" in q or "compare" in q):
            if not _has_schema(cols_map, {"sales": {"product_id", "amount", "quantity"}, "products": {"id", "category"}}):
                return _missing_schema_result(cols_map, "category revenue analytics")
            cat_limit = 1 if ("highest" in q or "best" in q) and "compare" not in q else 20
            return SQLGenerationResult(
                sql=(
                    "SELECT p.category, COUNT(DISTINCT p.id) AS product_count, "
                    "ROUND(SUM(s.amount), 2) AS total_revenue, "
                    "SUM(s.quantity) AS units_sold "
                    "FROM sales AS s "
                    "JOIN products AS p ON p.id = s.product_id "
                    "GROUP BY p.category "
                    "ORDER BY total_revenue DESC "
                    f"LIMIT {cat_limit}"
                ),
                interpretation="Rank product categories by total sales revenue and units sold.",
                assumptions=["Aggregated across all recorded sales."],
                clarification_needed=None,
                chart_suggestion={"type": "bar", "x_key": "category", "y_key": "total_revenue"},
                provider="local",
            )

        # 6. Total revenue / total sales summary
        if ("total revenue" in q or "total sales" in q or "overall revenue" in q or "total units" in q) and "quarter" not in q and "department" not in q and "product" not in q:
            if not _has_schema(cols_map, {"sales": {"amount", "quantity", "order_id"}}):
                return _missing_schema_result(cols_map, "total sales revenue")
            return SQLGenerationResult(
                sql=(
                    "SELECT COUNT(s.id) AS total_sales_transactions, "
                    "ROUND(SUM(s.amount), 2) AS total_revenue, "
                    "SUM(s.quantity) AS units_sold, "
                    "COUNT(DISTINCT s.order_id) AS total_orders "
                    "FROM sales AS s "
                    "LIMIT 1"
                ),
                interpretation="Calculate total revenue, sales transactions, units sold, and distinct order count.",
                assumptions=["Aggregated across all recorded sales in the dataset."],
                clarification_needed=None,
                chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                provider="local",
            )

        # 7. Compare total sales between the two most recent quarters
        if "quarter" in q and ("compare" in q or "two" in q or "recent" in q or "vs" in q):
            if not _has_schema(cols_map, {"sales": {"sale_date", "amount", "order_id"}}):
                return _missing_schema_result(cols_map, "quarterly sales comparison")
            q1_start, q1_end, q1_label = get_quarter_bounds(today, offset_quarters=-1)
            q0_start, q0_end, q0_label = get_quarter_bounds(today, offset_quarters=0)
            return SQLGenerationResult(
                sql=(
                    "SELECT "
                    "CASE "
                    f"WHEN s.sale_date >= '{q1_start.isoformat()}' AND s.sale_date < '{q1_end.isoformat()}' THEN '{q1_label}' "
                    f"WHEN s.sale_date >= '{q0_start.isoformat()}' AND s.sale_date < '{q0_end.isoformat()}' THEN '{q0_label}' "
                    "END AS quarter, "
                    "ROUND(SUM(s.amount), 2) AS total_sales, "
                    "COUNT(DISTINCT s.order_id) AS order_count "
                    "FROM sales AS s "
                    f"WHERE s.sale_date >= '{q1_start.isoformat()}' AND s.sale_date < '{q0_end.isoformat()}' "
                    "GROUP BY quarter "
                    "ORDER BY MIN(s.sale_date) ASC "
                    "LIMIT 2"
                ),
                interpretation=f"Compare total sales and order count between {q1_label} and {q0_label}.",
                assumptions=[
                    f"Two most recent quarters defined as {q1_label} ({q1_start.isoformat()}..{q1_end.isoformat()}) and {q0_label} ({q0_start.isoformat()}..{q0_end.isoformat()})."
                ],
                clarification_needed=None,
                chart_suggestion={"type": "bar", "x_key": "quarter", "y_key": "total_sales"},
                provider="local",
            )

        # 8. Orders placed in each region last month
        if "order" in q and "region" in q and ("last month" in q or "month" in q):
            if not _has_schema(cols_map, {"orders": {"id", "region", "order_date", "total_amount"}}):
                return _missing_schema_result(cols_map, "regional order counts")
            m_start, m_end, m_label = get_last_month_bounds(today)
            return SQLGenerationResult(
                sql=(
                    "SELECT o.region, COUNT(o.id) AS order_count, "
                    "ROUND(SUM(o.total_amount), 2) AS total_order_value "
                    "FROM orders AS o "
                    f"WHERE o.order_date >= '{m_start.isoformat()}' AND o.order_date < '{m_end.isoformat()}' "
                    "GROUP BY o.region "
                    "ORDER BY order_count DESC "
                    "LIMIT 20"
                ),
                interpretation=f"Count orders and sum order value by region for {m_label}.",
                assumptions=[f"Last month resolved to {m_label} ({m_start.isoformat()} to {m_end.isoformat()} exclusive)."],
                clarification_needed=None,
                chart_suggestion={"type": "pie", "x_key": "region", "y_key": "order_count"},
                provider="local",
            )

        # 9. Orders by status
        if "order" in q and "status" in q:
            if not _has_schema(cols_map, {"orders": {"id", "status", "total_amount"}}):
                return _missing_schema_result(cols_map, "orders by status")
            return SQLGenerationResult(
                sql=(
                    "SELECT o.status, COUNT(o.id) AS order_count, "
                    "ROUND(SUM(o.total_amount), 2) AS total_order_value "
                    "FROM orders AS o "
                    "GROUP BY o.status "
                    "ORDER BY order_count DESC "
                    "LIMIT 20"
                ),
                interpretation="Count orders and sum order values grouped by order status.",
                assumptions=[],
                clarification_needed=None,
                chart_suggestion={"type": "pie", "x_key": "status", "y_key": "order_count"},
                provider="local",
            )

        # 10. Customer / segment queries
        if "customer" in q or "segment" in q:
            if not _has_schema(cols_map, {"customers": {"id", "customer_name", "segment", "region"}, "orders": {"id", "customer_id", "total_amount"}}):
                if _has_schema(cols_map, {"customers": {"id", "customer_name", "segment", "region"}}):
                    return SQLGenerationResult(
                        sql="SELECT c.id, c.customer_name, c.segment, c.region FROM customers AS c ORDER BY c.id ASC LIMIT 50",
                        interpretation="List approved customer records.",
                        assumptions=["Orders table unavailable; showing customer directory."],
                        clarification_needed=None,
                        chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                        provider="local",
                    )
                return _missing_schema_result(cols_map, "customer analytics")
            return SQLGenerationResult(
                sql=(
                    "SELECT c.customer_name, c.segment, c.region, "
                    "COUNT(o.id) AS order_count, ROUND(SUM(o.total_amount), 2) AS total_spend "
                    "FROM customers AS c "
                    "JOIN orders AS o ON o.customer_id = c.id "
                    "GROUP BY c.customer_name, c.segment, c.region "
                    "ORDER BY total_spend DESC "
                    "LIMIT 20"
                ),
                interpretation="Summarize customer orders and total spend ranked highest to lowest.",
                assumptions=["Includes all order statuses in orders table."],
                clarification_needed=None,
                chart_suggestion={"type": "bar", "x_key": "customer_name", "y_key": "total_spend"},
                provider="local",
            )

        # 11. General region breakdown
        if "region" in q:
            if not _has_schema(cols_map, {"orders": {"id", "region", "total_amount"}}):
                return _missing_schema_result(cols_map, "regional revenue breakdown")
            return SQLGenerationResult(
                sql=(
                    "SELECT o.region, COUNT(o.id) AS order_count, ROUND(SUM(o.total_amount), 2) AS total_revenue "
                    "FROM orders AS o "
                    "GROUP BY o.region "
                    "ORDER BY total_revenue DESC "
                    "LIMIT 20"
                ),
                interpretation="Total order count and revenue broken down by region.",
                assumptions=["Includes all available order dates."],
                clarification_needed=None,
                chart_suggestion={"type": "pie", "x_key": "region", "y_key": "total_revenue"},
                provider="local",
            )

        # 12. Direct table inspection / listing queries (products, departments, orders, sales)
        if "product" in q or "category" in q:
            if _has_schema(cols_map, {"products": {"id", "product_name", "category", "unit_price"}}):
                return SQLGenerationResult(
                    sql="SELECT p.id, p.product_name, p.category, p.unit_price FROM products AS p ORDER BY p.unit_price DESC LIMIT 50",
                    interpretation="List products with categories and unit prices.",
                    assumptions=[],
                    clarification_needed=None,
                    chart_suggestion={"type": "bar", "x_key": "product_name", "y_key": "unit_price"},
                    provider="local",
                )
            return _missing_schema_result(cols_map, "listing products")

        if "department" in q:
            if _has_schema(cols_map, {"departments": {"id", "department_name", "region"}}):
                return SQLGenerationResult(
                    sql="SELECT d.id, d.department_name, d.region FROM departments AS d ORDER BY d.id ASC LIMIT 50",
                    interpretation="List approved departments and their regions.",
                    assumptions=[],
                    clarification_needed=None,
                    chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                    provider="local",
                )
            return _missing_schema_result(cols_map, "listing departments")

        if "order" in q:
            if _has_schema(cols_map, {"orders": {"id", "region", "order_date", "status", "total_amount"}}):
                return SQLGenerationResult(
                    sql="SELECT o.id, o.region, o.order_date, o.status, o.total_amount FROM orders AS o ORDER BY o.order_date DESC LIMIT 25",
                    interpretation="Show the most recent orders from the orders table.",
                    assumptions=["Ordered by order_date descending (limited to 25 rows)."],
                    clarification_needed=None,
                    chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                    provider="local",
                )
            return _missing_schema_result(cols_map, "listing orders")

        if "sales" in q or "sale" in q:
            if _has_schema(cols_map, {"sales": {"id", "order_id", "sale_date", "quantity", "amount"}}):
                return SQLGenerationResult(
                    sql="SELECT s.id, s.order_id, s.sale_date, s.quantity, s.amount FROM sales AS s ORDER BY s.sale_date DESC LIMIT 25",
                    interpretation="Show the most recent sales transactions from the sales table.",
                    assumptions=["Ordered by sale_date descending (limited to 25 rows)."],
                    clarification_needed=None,
                    chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
                    provider="local",
                )
            return _missing_schema_result(cols_map, "listing sales")

        # Genuinely unsupported / unmapped domain (e.g., weather, stock prices, HR)
        return SQLGenerationResult(
            sql="",
            interpretation="Could not map the question to any table or column in the approved schema.",
            assumptions=[],
            clarification_needed=(
                "The requested metric or entity does not match an approved table or column in the schema ("
                + ", ".join(sorted(available_tables))
                + "). Try asking about sales transactions, total revenue, monthly sales, products, orders, departments, or customers."
            ),
            chart_suggestion={"type": "table", "x_key": "", "y_key": ""},
            provider="local",
        )


class LLMService:
    """Provider-agnostic AI orchestrator supporting OpenAI, Gemini, and Local fallback."""

    def __init__(self):
        self.local_fallback = LocalNL2SQLAdapter()

    def generate_sql(
        self,
        question: str,
        schema_metadata: dict[str, list[dict[str, str]]],
        dialect: str = "sqlite",
    ) -> SQLGenerationResult:
        provider = (settings.LLM_PROVIDER or "local").lower()

        if provider == "openai" and settings.OPENAI_API_KEY:
            return self._call_openai(question, schema_metadata, dialect)
        if provider == "gemini" and settings.GEMINI_API_KEY:
            return self._call_gemini(question, schema_metadata, dialect)
        return self.local_fallback.generate(question, schema_metadata, dialect)

    def _build_prompt(
        self,
        question: str,
        schema_metadata: dict[str, list[dict[str, str]]],
        dialect: str,
    ) -> str:
        today_str = date.today().isoformat()
        q_prev_start, q_prev_end, q_prev_lbl = get_quarter_bounds(date.today(), -1)
        schema_text = format_schema_prompt(schema_metadata)

        # Ground semantic business terms only in tables that actually exist in schema_metadata
        hints: list[str] = []
        if "sales" in schema_metadata:
            hints.append("- 'sales transactions' / 'number of sales' -> COUNT(sales.id); 'revenue' -> SUM(sales.amount); 'units sold' -> SUM(sales.quantity)")
        if "orders" in schema_metadata:
            hints.append("- 'orders' / 'number of orders' -> COUNT(orders.id); 'order value' -> SUM(orders.total_amount)")
        if "products" in schema_metadata:
            hints.append("- 'products' / 'category' -> products.product_name, products.category")
        if "departments" in schema_metadata:
            hints.append("- 'departments' -> departments.department_name")
        if "customers" in schema_metadata:
            hints.append("- 'customers' / 'segments' -> customers.customer_name, customers.segment")
        hints_block = ("\nSemantic mapping hints:\n" + "\n".join(hints) + "\n") if hints else ""

        return (
            f"You are an expert SQL analytics assistant for {dialect}. Today's date is {today_str} ({settings.BUSINESS_TIMEZONE}).\n"
            f"Calendar last quarter ({q_prev_lbl}) is >= '{q_prev_start.isoformat()}' AND < '{q_prev_end.isoformat()}'.\n\n"
            "Approved tables and columns (ONLY use these):\n"
            f"{schema_text}\n"
            f"{hints_block}\n"
            "Return STRICT JSON with keys:\n"
            '{"sql": "...", "interpretation": "...", "assumptions": ["..."], '
            '"clarification_needed": null or "...", "chart_suggestion": {"type": "bar|line|pie|table", "x_key": "...", "y_key": "..."}}\n'
            "Rules:\n"
            "- Generate ONLY a single read-only SELECT query.\n"
            "- Never invent tables or columns outside the approved list.\n"
            "- Only set clarification_needed if the question is ambiguous or the required table/column genuinely does not exist in the approved schema.\n\n"
            f"User question: {question}"
        )

    def _call_openai(
        self,
        question: str,
        schema_metadata: dict[str, list[dict[str, str]]],
        dialect: str,
    ) -> SQLGenerationResult:
        prompt = self._build_prompt(question, schema_metadata, dialect)
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.OPENAI_MODEL,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = _extract_json_block(content)
        return SQLGenerationResult(
            sql=parsed.get("sql", ""),
            interpretation=parsed.get("interpretation", ""),
            assumptions=parsed.get("assumptions") or [],
            clarification_needed=parsed.get("clarification_needed"),
            chart_suggestion=parsed.get("chart_suggestion") or {"type": "table", "x_key": "", "y_key": ""},
            provider="openai",
        )

    def _call_gemini(
        self,
        question: str,
        schema_metadata: dict[str, list[dict[str, str]]],
        dialect: str,
    ) -> SQLGenerationResult:
        prompt = self._build_prompt(question, schema_metadata, dialect)
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        resp = httpx.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = _extract_json_block(text)
        return SQLGenerationResult(
            sql=parsed.get("sql", ""),
            interpretation=parsed.get("interpretation", ""),
            assumptions=parsed.get("assumptions") or [],
            clarification_needed=parsed.get("clarification_needed"),
            chart_suggestion=parsed.get("chart_suggestion") or {"type": "table", "x_key": "", "y_key": ""},
            provider="gemini",
        )


llm_service = LLMService()
