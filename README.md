# Retail Data Warehouse — HybridJoin ETL Pipeline

> A near-real-time data warehouse implementation using the **HybridJoin** algorithm: concurrent producer-consumer threads stream, join, and load retail transaction data into a star schema optimized for OLAP analytics.

[![Python](https://img.shields.io/badge/Python-3.7+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![MySQL](https://img.shields.io/badge/MySQL-8.0+-4479A1?style=flat-square&logo=mysql&logoColor=white)](https://www.mysql.com)


---

## Check the sample without MySQL

Run `python check_sample.py` from the repository root with Python 3. The [check](check_sample.py) matches each transaction to a customer and product, then sums quantity × unit price with decimal arithmetic.

```text
550,068 rows | 44,507,719.58 total sales
```

These totals describe the bundled CSVs. Use them to catch missing or duplicated rows after a fresh load. Database speed depends on the server and commit settings.

## Overview

This project implements a retail data warehouse for a large-scale transactional dataset (modelled on Walmart-style retail operations). The core innovation is a **custom HybridJoin algorithm** that processes streaming transaction data in real-time, enriching it with customer and product master data before loading into a denormalized star schema fact table.

**Key Technical Challenges Solved:**

- Joining streaming transactional data with in-memory master data at scale
- Thread-safe concurrent producer-consumer architecture
- Star schema design optimized for multi-dimensional OLAP queries

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        TXN[transactional_data.csv\n~550K rows]
        CUST[customer_master_data.csv\n5,891 customers]
        PROD[product_master_data.csv\n3,631 products]
    end

    subgraph HybridJoin Algorithm
        PROD_THREAD[Producer Thread\nStreams transactions\ninto buffer]
        JOIN_THREAD[Join Processor Thread\nIn-memory hash join\n+ disk partitioning]
    end

    subgraph Star Schema DW
        FACT[fact_sales]
        DC[dim_customer]
        DP[dim_product]
        DD[dim_date]
        DS[dim_store]
        DSUP[dim_supplier]
    end

    CUST --> JOIN_THREAD
    PROD --> JOIN_THREAD
    TXN --> PROD_THREAD --> JOIN_THREAD --> FACT
    JOIN_THREAD --> DC & DP & DD & DS & DSUP
```

---

## Star Schema

| Table | Type | Description |
|:------|:-----|:------------|
| `fact_sales` | Fact | Order ID, keys to all dimensions, quantity, total amount |
| `dim_customer` | Dimension | Customer demographics: gender, age, occupation, city category |
| `dim_product` | Dimension | Product catalog with category and pricing |
| `dim_date` | Dimension | Time dimension: year, quarter, month, day |
| `dim_store` | Dimension | Store location and details |
| `dim_supplier` | Dimension | Supplier information |
| `STORE_QUARTERLY_SALES` | View | Pre-aggregated quarterly revenue by store |

---

## HybridJoin Algorithm

The algorithm uses two concurrent threads:

| Thread | Role |
|:-------|:-----|
| **Producer** | Reads `transactional_data.csv` row-by-row, adds tuples to a shared buffer |
| **Join Processor** | Consumes buffer, performs in-memory hash join against master data, loads results into the star schema |

**Parameters (tunable in `hybrid_join.py`):**

| Parameter | Default | Description |
|:----------|:--------|:------------|
| Hash Table Size (`hs`) | 10,000 slots | In-memory hash table capacity |
| Disk Partition Size (`vp`) | 500 tuples | Spillover threshold for disk-based partitioning |
| Stream buffer delay | 0.01 seconds | Producer pacing to control memory pressure |

---

## Project Structure

```
retail-data-warehouse-design/
├── Create-DW.sql                  # Star schema DDL (tables + view)
├── hybrid_join.py                 # HybridJoin algorithm implementation
├── queries.sql                    # 20 analytical OLAP queries
├── customer_master_data.csv       # Customer master data (5,891 records)
├── product_master_data.csv        # Product master data (3,631 records)
├── transactional_data.csv         # Transaction stream data (~25MB)
└── README.md
```

---

## Load a fresh warehouse

**Use a new, disposable MySQL 8 database.** [Create-DW.sql](Create-DW.sql) drops existing warehouse tables. The analytics queries use window functions and common table expressions. Run these commands from the repository root with a local demo account. The Python prompt echoes the password, so keep it off shared screens.

```sh
python -m pip install mysql-connector-python pandas
mysql -u demo -p -e "CREATE DATABASE walmart_dw"
mysql -u demo -p walmart_dw < Create-DW.sql
python hybrid_join.py
```

Enter the same database and account when prompted. After the load, compare the fact table with the source check above before running the [20 analytical queries](queries.sql).

```sql
SELECT COUNT(*) AS rows_loaded, SUM(total_amount) AS sales FROM fact_sales;
```

## Sample OLAP Queries

```sql
-- Top Revenue-Generating Product Categories
SELECT dp.Product_Category, SUM(fs.total_amount) AS revenue
FROM fact_sales fs
JOIN dim_product dp ON fs.product_key = dp.product_key
GROUP BY dp.Product_Category
ORDER BY revenue DESC
LIMIT 10;

-- Customer Demographics: Revenue by City & Occupation
SELECT dc.City_Category, dc.Occupation, SUM(fs.total_amount) AS total_spend
FROM fact_sales fs
JOIN dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.City_Category, dc.Occupation
ORDER BY total_spend DESC;
```

> Full set of 20 analytical queries available in [`queries.sql`](queries.sql)
