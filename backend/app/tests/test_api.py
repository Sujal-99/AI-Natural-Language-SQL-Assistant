import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    return body["data"]["access_token"]


def test_health_and_unauthenticated_protection(client: TestClient):
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/analytics/query", json={"question": "test", "data_source_id": 1}).status_code == 401
    assert client.get("/api/admin/users").status_code == 401


def test_rbac_enforcement(client: TestClient):
    user_token = _login(client, "maya@dlite.io", "DemoUser123!")
    resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {user_token}"})
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "question",
    [
        "Which department had the highest sales last quarter?",
        "Show monthly sales totals for the current year.",
        "Which five products generated the most revenue?",
        "Compare total sales between the two most recent quarters.",
        "How many orders were placed in each region last month?",
    ],
)
def test_appendix_b_demo_questions(client: TestClient, question: str):
    token = _login(client, "maya@dlite.io", "DemoUser123!")
    resp = client.post(
        "/api/analytics/query",
        json={"question": question, "data_source_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    data = body["data"]
    assert data["status"] == "SUCCESS"
    assert data["row_count"] >= 1
    assert "SELECT" in data["sql"].upper()
    assert data["chart"]["recommended"] in {"bar", "line", "pie", "table"}


def test_blocks_restricted_table_and_records_audit(client: TestClient):
    user_token = _login(client, "maya@dlite.io", "DemoUser123!")
    resp = client.post(
        "/api/analytics/query",
        json={"question": "Show me employee salary from payroll", "data_source_id": 1},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "TABLE_NOT_ALLOWED"

    admin_token = _login(client, "admin@dlite.io", "DemoAdmin123!")
    audit_resp = client.get("/api/admin/audit-logs", headers={"Authorization": f"Bearer {admin_token}"})
    assert audit_resp.status_code == 200
    actions = [item["action"] for item in audit_resp.json()["data"]["items"]]
    assert "SQL_VALIDATION_BLOCKED" in actions


def test_clarification_history_and_feedback(client: TestClient):
    token = _login(client, "maya@dlite.io", "DemoUser123!")
    clar_resp = client.post(
        "/api/analytics/query",
        json={"question": "help", "data_source_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert clar_resp.status_code == 200
    assert clar_resp.json()["data"]["status"] == "CLARIFICATION_NEEDED"

    hist_resp = client.get("/api/analytics/history", headers={"Authorization": f"Bearer {token}"})
    assert hist_resp.status_code == 200
    items = hist_resp.json()["data"]["items"]
    assert len(items) >= 1
    first_id = items[0]["id"]

    fb_resp = client.post(
        "/api/analytics/feedback",
        json={"query_id": first_id, "rating": "helpful", "comment": "Clear response"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert fb_resp.status_code == 200
    assert fb_resp.json()["data"]["rating"] == "helpful"


def test_dashboard_summary_endpoint(client: TestClient):
    token = _login(client, "maya@dlite.io", "DemoUser123!")
    resp = client.get("/api/analytics/summary?data_source_id=1", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total_revenue"] > 0
    assert data["total_products"] == 7
    assert data["total_units_sold"] > 0
    assert data["top_product_name"] != "—"
    assert data["top_product_revenue"] > 0


@pytest.mark.parametrize(
    "question",
    [
        "Which product generated the highest revenue?",
        "Show the top 5 products by revenue.",
        "What is the total revenue?",
        "Show monthly sales.",
        "Compare product sales.",
        "Which category generated the highest revenue?",
    ],
)
def test_new_example_questions(client: TestClient, question: str):
    token = _login(client, "maya@dlite.io", "DemoUser123!")
    resp = client.post(
        "/api/analytics/query",
        json={"question": question, "data_source_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert body["data"]["status"] == "SUCCESS"
    assert body["data"]["row_count"] >= 1


def test_sales_transactions_count_and_schema_matching(client: TestClient):
    token = _login(client, "maya@dlite.io", "DemoUser123!")

    # Exact regression test for user-reported issue
    resp = client.post(
        "/api/analytics/query",
        json={"question": "Show the total number of sales transactions.", "data_source_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["status"] == "SUCCESS"
    assert "COUNT" in data["sql"].upper()
    assert "SALES" in data["sql"].upper()
    assert data["row_count"] == 1
    assert data["rows"][0]["total_sales_transactions"] > 0

    # Additional count / listing schema-mapped queries
    for q in [
        "How many orders are there?",
        "How many customers do we have?",
        "Show orders by status.",
    ]:
        r = client.post(
            "/api/analytics/query",
            json={"question": q, "data_source_id": 1},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "SUCCESS"
        assert r.json()["data"]["row_count"] >= 1

    # Genuinely unsupported domain triggers clarification instead of guessing
    unsupported = client.post(
        "/api/analytics/query",
        json={"question": "What is the weather forecast tomorrow?", "data_source_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert unsupported.status_code == 200
    assert unsupported.json()["data"]["status"] == "CLARIFICATION_NEEDED"


def test_local_adapter_respects_missing_schema_tables():
    from app.services.ai.llm_adapter import LocalNL2SQLAdapter

    adapter = LocalNL2SQLAdapter()
    # Provide schema without sales or orders
    res = adapter.generate(
        "Show the total number of sales transactions.",
        schema_metadata={"products": [{"name": "id", "type": "INTEGER"}]},
    )
    assert res.sql == ""
    assert res.clarification_needed is not None
    assert "products" in res.clarification_needed


def test_chart_metadata_and_rows_match_direct_sql_execution(client: TestClient):
    import sqlite3
    from app.core.config import DATA_DIR

    token = _login(client, "maya@dlite.io", "DemoUser123!")
    analytics_db = DATA_DIR / "analytics.db"
    conn = sqlite3.connect(str(analytics_db))

    cases = [
        ("Show the top 5 products by revenue.", "bar", "product_name", "total_revenue"),
        ("Show monthly sales.", "line", "month", "total_revenue"),
        ("How many orders were placed in each region last month?", "pie", "region", "order_count"),
        ("Compare product sales.", "bar", "product_name", "total_revenue"),
        ("Which category generated the highest revenue?", "bar", "category", "total_revenue"),
        ("What is the total revenue?", "table", "", ""),
        ("Show the total number of sales transactions.", "table", "", ""),
        ("How many products are there?", "table", "", ""),
    ]

    try:
        for question, expected_chart, expected_x, expected_y in cases:
            resp = client.post(
                "/api/analytics/query",
                json={"question": question, "data_source_id": 1},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert resp.status_code == 200, f"Failed for: {question}"
            data = resp.json()["data"]
            assert data["status"] == "SUCCESS"
            assert data["chart"]["recommended"] == expected_chart
            assert data["chart"]["x_key"] == expected_x
            assert data["chart"]["y_key"] == expected_y

            # Execute the exact generated SQL directly on analytics.db and verify 100% parity
            cur = conn.execute(data["sql"])
            direct_cols = [d[0] for d in cur.description]
            direct_rows = cur.fetchall()
            assert data["columns"] == direct_cols
            assert data["row_count"] == len(direct_rows)
            for idx, row_obj in enumerate(data["rows"]):
                for col_idx, col_name in enumerate(direct_cols):
                    expected_val = direct_rows[idx][col_idx]
                    if isinstance(expected_val, float):
                        expected_val = round(expected_val, 2)
                    assert row_obj[col_name] == expected_val
    finally:
        conn.close()
