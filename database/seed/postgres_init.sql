-- PostgreSQL read-only role and sample business schema for production/Docker deployment
CREATE ROLE dlite_ro WITH LOGIN PASSWORD 'dlite_ro_password';

CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    region VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(80) NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(150) NOT NULL,
    segment VARCHAR(64) NOT NULL,
    region VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    region VARCHAR(64) NOT NULL,
    order_date DATE NOT NULL,
    status VARCHAR(32) NOT NULL,
    total_amount NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS sales (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    department_id INTEGER NOT NULL REFERENCES departments(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    sale_date DATE NOT NULL,
    quantity INTEGER NOT NULL,
    amount NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS payroll_restricted (
    id SERIAL PRIMARY KEY,
    employee_name VARCHAR(120) NOT NULL,
    salary NUMERIC(12, 2) NOT NULL,
    ssn_last4 VARCHAR(4) NOT NULL
);

GRANT USAGE ON SCHEMA public TO dlite_ro;
GRANT SELECT ON departments, products, customers, orders, sales TO dlite_ro;
REVOKE ALL ON payroll_restricted FROM dlite_ro;
