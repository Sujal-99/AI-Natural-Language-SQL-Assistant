import json
import random
from datetime import date, timedelta
from sqlalchemy import text

from app.core.database import AppSessionLocal, analytics_rw_engine, app_engine
from app.core.security import hash_password
from app.models.app_models import (
    AllowedObject,
    AuditLog,
    Base,
    DataSource,
    QueryHistory,
    Role,
    User,
)


def _seed_analytics_db() -> None:
    """Create and populate the sample business analytics database dynamically around today's date."""
    with analytics_rw_engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY,
                department_name TEXT NOT NULL UNIQUE,
                region TEXT NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit_price REAL NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY,
                customer_name TEXT NOT NULL,
                segment TEXT NOT NULL,
                region TEXT NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL REFERENCES customers(id),
                region TEXT NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT NOT NULL,
                total_amount REAL NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(id),
                department_id INTEGER NOT NULL REFERENCES departments(id),
                product_id INTEGER NOT NULL REFERENCES products(id),
                sale_date TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                amount REAL NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS payroll_restricted (
                id INTEGER PRIMARY KEY,
                employee_name TEXT NOT NULL,
                salary REAL NOT NULL,
                ssn_last4 TEXT NOT NULL
            )
        """))

        existing_sales = conn.execute(text("SELECT COUNT(*) FROM sales")).scalar() or 0
        if existing_sales > 0:
            return

        departments = [
            (1, "Enterprise Cloud", "North America"),
            (2, "AI & Automation", "North America"),
            (3, "Retail Commerce", "Europe"),
            (4, "FinTech Solutions", "APAC"),
            (5, "Healthcare Systems", "Europe"),
        ]
        for row in departments:
            conn.execute(
                text("INSERT INTO departments (id, department_name, region) VALUES (:id, :name, :region)"),
                {"id": row[0], "name": row[1], "region": row[2]},
            )

        products = [
            (1, "dlite Query Core", "Platform", 2400.00),
            (2, "Schema Guard Pro", "Security", 1850.00),
            (3, "Pulse BI Connector", "Integrations", 1200.00),
            (4, "AuditVault Stream", "Compliance", 3100.00),
            (5, "VectorCache Engine", "Performance", 1600.00),
            (6, "SQL Copilot Seat", "AI Add-on", 450.00),
            (7, "ExecReport Pack", "Reporting", 950.00),
        ]
        for row in products:
            conn.execute(
                text("INSERT INTO products (id, product_name, category, unit_price) VALUES (:id, :name, :cat, :price)"),
                {"id": row[0], "name": row[1], "cat": row[2], "price": row[3]},
            )

        customers = [
            (1, "Acme Corp", "Enterprise", "North America"),
            (2, "Globex Inc", "Enterprise", "North America"),
            (3, "Soylent Labs", "Mid-Market", "Europe"),
            (4, "Initech Systems", "Mid-Market", "North America"),
            (5, "Umbrella Health", "Enterprise", "Europe"),
            (6, "Stark Logistics", "Enterprise", "APAC"),
            (7, "Hooli Ventures", "Startup", "APAC"),
            (8, "Wayne Retail", "Mid-Market", "LATAM"),
        ]
        for row in customers:
            conn.execute(
                text("INSERT INTO customers (id, customer_name, segment, region) VALUES (:id, :name, :seg, :reg)"),
                {"id": row[0], "name": row[1], "seg": row[2], "reg": row[3]},
            )

        conn.execute(
            text("INSERT INTO payroll_restricted (id, employee_name, salary, ssn_last4) VALUES (1, 'Alice Smith', 185000, '4821')")
        )

        # Deterministic synthetic data covering all 12 months of the current year + previous year
        rng = random.Random(42)
        today = date.today()
        current_year = today.year

        # Department revenue multipliers so Enterprise Cloud & AI & Automation clearly lead
        dept_weights = {1: 1.55, 2: 1.9, 3: 1.1, 4: 1.35, 5: 0.95}
        product_weights = {1: 1.6, 2: 1.3, 3: 0.9, 4: 1.8, 5: 1.1, 6: 0.7, 7: 0.8}
        regions = ["North America", "Europe", "APAC", "LATAM"]

        order_id = 1
        sale_id = 1

        # Generate monthly sales across previous year (Q4) and every month of current year up to today
        months_to_seed: list[tuple[int, int]] = [
            (current_year - 1, 10),
            (current_year - 1, 11),
            (current_year - 1, 12),
        ]
        for m in range(1, today.month + 1):
            months_to_seed.append((current_year, m))

        for yr, mo in months_to_seed:
            max_day = today.day if (yr == today.year and mo == today.month) else 26
            orders_in_month = 14 if yr == current_year else 10
            for i in range(orders_in_month):
                day = min(max_day, max(1, (i * 2) % max_day + 1))
                dt_str = date(yr, mo, day).isoformat()
                cust_id = ((order_id - 1) % len(customers)) + 1
                region = regions[(order_id + mo) % len(regions)]
                status = "completed" if i % 9 != 0 else "processing"

                line_items = rng.randint(1, 3)
                order_total = 0.0
                pending_sales = []
                for _ in range(line_items):
                    dept_id = rng.choices([1, 2, 3, 4, 5], weights=[3, 4, 2, 3, 2], k=1)[0]
                    prod_id = rng.choices([1, 2, 3, 4, 5, 6, 7], weights=[4, 3, 2, 4, 2, 2, 2], k=1)[0]
                    qty = rng.randint(1, 6)
                    base_price = products[prod_id - 1][3]
                    # Make Q3 / recent quarters distinctly stronger
                    season_boost = 1.25 if mo in (7, 8, 9, 10, 11, 12) else 1.0
                    amt = round(qty * base_price * dept_weights[dept_id] * product_weights[prod_id] * 0.45 * season_boost, 2)
                    order_total += amt
                    pending_sales.append((sale_id, order_id, dept_id, prod_id, dt_str, qty, amt))
                    sale_id += 1

                conn.execute(
                    text("""
                        INSERT INTO orders (id, customer_id, region, order_date, status, total_amount)
                        VALUES (:id, :cid, :reg, :odt, :st, :tot)
                    """),
                    {
                        "id": order_id,
                        "cid": cust_id,
                        "reg": region,
                        "odt": dt_str,
                        "st": status,
                        "tot": round(order_total, 2),
                    },
                )
                for s in pending_sales:
                    conn.execute(
                        text("""
                            INSERT INTO sales (id, order_id, department_id, product_id, sale_date, quantity, amount)
                            VALUES (:id, :oid, :did, :pid, :sdt, :qty, :amt)
                        """),
                        {
                            "id": s[0],
                            "oid": s[1],
                            "did": s[2],
                            "pid": s[3],
                            "sdt": s[4],
                            "qty": s[5],
                            "amt": s[6],
                        },
                    )
                order_id += 1


def init_and_seed() -> None:
    Base.metadata.create_all(bind=app_engine)
    _seed_analytics_db()

    db = AppSessionLocal()
    try:
        role_defs = {
            "business_user": "Submit plain-English questions, view results, inspect SQL, and view own history.",
            "analyst": "Business user permissions plus team query history and answer quality review.",
            "admin": "Full system administration: users, data sources, table allow-lists, and audit logs.",
        }
        roles_map: dict[str, Role] = {}
        for r_name, r_desc in role_defs.items():
            role = db.query(Role).filter(Role.name == r_name).first()
            if not role:
                role = Role(name=r_name, description=r_desc)
                db.add(role)
                db.flush()
            roles_map[r_name] = role

        demo_users = [
            ("Maya Lin", "maya@dlite.io", "DemoUser123!", "business_user"),
            ("Alex Rivera", "alex@dlite.io", "DemoAnalyst123!", "analyst"),
            ("Jordan Vance", "admin@dlite.io", "DemoAdmin123!", "admin"),
        ]
        admin_user: User | None = None
        business_user: User | None = None
        for name, email, pw, role_name in demo_users:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    name=name,
                    email=email,
                    password_hash=hash_password(pw),
                    role_id=roles_map[role_name].id,
                    is_active=True,
                )
                db.add(user)
                db.flush()
            if role_name == "admin":
                admin_user = user
            if role_name == "business_user":
                business_user = user

        ds = db.query(DataSource).filter(DataSource.name == "Corporate Sales Warehouse").first()
        if not ds:
            ds = DataSource(
                name="Corporate Sales Warehouse",
                description="Primary read-only relational sales, orders, products, customers, and departments dataset.",
                db_type="sqlite",
                host_ref="env:ANALYTICS_DATABASE_URL",
                database_name="dlite_analytics",
                is_active=True,
                created_by=admin_user.id if admin_user else None,
            )
            db.add(ds)
            db.flush()

        allowed_defs = [
            ("departments", "Business departments and regional ownership", True),
            ("products", "Product catalog, categories, and unit prices", True),
            ("customers", "Customer accounts, segments, and regions", True),
            ("orders", "Order headers, status, dates, and totals", True),
            ("sales", "Line-item sales revenue, quantities, and dates", True),
            ("payroll_restricted", "Restricted HR compensation table (blocked by default)", False),
        ]
        for tbl_name, desc, allowed in allowed_defs:
            existing_obj = (
                db.query(AllowedObject)
                .filter(AllowedObject.data_source_id == ds.id, AllowedObject.table_name == tbl_name)
                .first()
            )
            if not existing_obj:
                db.add(
                    AllowedObject(
                        data_source_id=ds.id,
                        schema_name="main",
                        table_name=tbl_name,
                        description=desc,
                        is_allowed=allowed,
                    )
                )

        if db.query(AuditLog).count() == 0 and admin_user:
            db.add(
                AuditLog(
                    actor_user_id=admin_user.id,
                    action="SYSTEM_INITIALIZED",
                    resource_type="data_source",
                    resource_id=str(ds.id),
                    metadata_json=json.dumps({"allowed_tables": 5, "restricted_tables": 1}),
                )
            )

        if db.query(QueryHistory).count() == 0 and business_user:
            db.add(
                QueryHistory(
                    user_id=business_user.id,
                    data_source_id=ds.id,
                    question="Which five products generated the most revenue?",
                    interpretation="Aggregate total sales amount by product and return top 5.",
                    generated_sql=(
                        "SELECT p.product_name, ROUND(SUM(s.amount), 2) AS total_revenue "
                        "FROM sales AS s JOIN products AS p ON p.id = s.product_id "
                        "GROUP BY p.product_name ORDER BY total_revenue DESC LIMIT 5"
                    ),
                    answer_summary="Top revenue products were retrieved from the verified sales warehouse.",
                    status="SUCCESS",
                    duration_ms=18,
                    row_count=5,
                    result_preview_json=json.dumps({"columns": ["product_name", "total_revenue"], "rows": []}),
                    chart_meta_json=json.dumps({"recommended": "bar", "x_key": "product_name", "y_key": "total_revenue"}),
                )
            )

        db.commit()
    finally:
        db.close()
