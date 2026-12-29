import pytest
from app.services.sql_validation.validator import SQLValidationError, validate_and_normalize_sql


SCHEMA = {
    "departments": [
        {"name": "id", "type": "INTEGER"},
        {"name": "department_name", "type": "TEXT"},
        {"name": "region", "type": "TEXT"},
    ],
    "sales": [
        {"name": "id", "type": "INTEGER"},
        {"name": "department_id", "type": "INTEGER"},
        {"name": "sale_date", "type": "TEXT"},
        {"name": "amount", "type": "REAL"},
    ],
}
ALLOWED = {"departments", "sales"}


def test_allows_valid_select_with_join_and_injects_limit():
    res = validate_and_normalize_sql(
        "SELECT d.department_name, SUM(s.amount) AS total_sales "
        "FROM sales s JOIN departments d ON d.id = s.department_id "
        "GROUP BY d.department_name ORDER BY total_sales DESC",
        allowed_tables=ALLOWED,
        schema_metadata=SCHEMA,
        max_rows=100,
    )
    assert "LIMIT 100" in res.sql.upper()
    assert set(res.referenced_tables) == {"sales", "departments"}


def test_allows_cte_query():
    res = validate_and_normalize_sql(
        "WITH dept_totals AS ("
        "  SELECT department_id, SUM(amount) AS total FROM sales GROUP BY department_id"
        ") "
        "SELECT d.department_name, dt.total FROM dept_totals dt "
        "JOIN departments d ON d.id = dt.department_id LIMIT 10",
        allowed_tables=ALLOWED,
        schema_metadata=SCHEMA,
        max_rows=100,
    )
    assert "dept_totals" not in res.referenced_tables
    assert set(res.referenced_tables) == {"sales", "departments"}


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DROP TABLE sales",
        "DELETE FROM sales WHERE id = 1",
        "UPDATE sales SET amount = 0",
        "INSERT INTO departments (id, department_name, region) VALUES (99, 'Hack', 'US')",
        "SELECT * FROM sales; DROP TABLE sales;",
        "SELECT * FROM payroll_restricted",
        "SELECT name FROM sqlite_master",
        "PRAGMA table_info(sales)",
    ],
)
def test_blocks_unsafe_and_disallowed_sql(bad_sql):
    with pytest.raises(SQLValidationError):
        validate_and_normalize_sql(
            bad_sql,
            allowed_tables=ALLOWED,
            schema_metadata=SCHEMA,
            max_rows=100,
        )


def test_blocks_unknown_column():
    with pytest.raises(SQLValidationError) as exc:
        validate_and_normalize_sql(
            "SELECT d.secret_column FROM departments d",
            allowed_tables=ALLOWED,
            schema_metadata=SCHEMA,
            max_rows=100,
        )
    assert exc.value.code == "UNKNOWN_COLUMN"


def test_clamps_excessive_limit():
    res = validate_and_normalize_sql(
        "SELECT id, amount FROM sales LIMIT 99999",
        allowed_tables=ALLOWED,
        schema_metadata=SCHEMA,
        max_rows=50,
    )
    assert "LIMIT 50" in res.sql.upper()
