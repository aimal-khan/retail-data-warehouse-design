# Retail Data Warehouse — HybridJoin ETL Pipeline

> Near-real-time data warehouse for retail analytics, using a custom HybridJoin algorithm for streaming ETL and a star schema for OLAP queries.

## Overview

This system solves the classic retail analytics challenge: consolidating fragmented transactional data from multiple sources into a unified, query-optimized structure. The solution implements a **streaming ETL pipeline** that enriches sales transactions with customer and product master data, then loads them into a star schema designed for fast analytical queries.

## System Context

**Data Sources:**
- Point-of-Sale transaction stream (500K+ records)
- Customer master data (5,800+ customers)
- Product catalog with store/supplier metadata (3,600+ SKUs)

**Consumers:**
- BI dashboards (Power BI / Tableau)
- Ad-hoc SQL queries from analysts
- Scheduled business reports

## Architecture

```mermaid
flowchart LR
    subgraph Data Sources
        T[Transaction Stream]
        C[Customer Master]
        P[Product Master]
    end

    subgraph HybridJoin Engine
        HT[Hash Table]
        Q[FIFO Queue]
        TH[Thread Pool]
    end

    subgraph Star Schema DWH
        F[fact_sales]
        D1[dim_customer]
        D2[dim_product]
        D3[dim_date]
        D4[dim_store]
        D5[dim_supplier]
    end

    subgraph Analytics
        BI[BI Dashboards]
        SQL[OLAP Queries]
    end

    T --> TH
    C --> HT
    P --> HT
    TH --> HT
    HT --> Q
    Q --> F
    F --> BI
    D1 --> BI
    D2 --> BI
    D3 --> SQL
    D4 --> SQL
    D5 --> SQL
```

## Design Decisions & Trade-Offs

| Decision | Rationale |
|:---------|:----------|
| **HybridJoin over batch join** | Enables near-real-time loading; reduces memory pressure by processing streams incrementally. |
| **Star schema (not snowflake)** | Prioritizes query performance; denormalized dimensions eliminate multi-hop joins. |
| **Threaded producer/consumer model** | Decouples data ingestion from transformation; allows backpressure handling. |
| **Surrogate keys for dimensions** | Enables SCD handling and faster fact table joins via integer keys. |

## Implementation Approach

### ETL Engine (`hybrid_join.py`)

The core of this system is a Python implementation of the **HybridJoin algorithm**:

1. **Producer Thread**: Reads transactional CSV as a stream, simulating real-time ingestion.
2. **Hash Table**: Maintains master data lookups (customer + product) for enrichment.
3. **FIFO Queue**: Tracks tuple processing order for eviction and memory management.
4. **Consumer Thread**: Probes hash table, enriches tuples, and inserts into the data warehouse.

```python
# Simplified flow
stream_tuple = get_next_transaction()
join_key = stream_tuple['Customer_ID']
customer_data = hash_table.probe(join_key)
enriched = merge(stream_tuple, customer_data)
insert_to_fact_table(enriched)
```

### Star Schema (`Create-DW.sql`)

- **Fact Table**: `fact_sales` — orderID, quantity, total_amount, foreign keys to all dimensions.
- **Dimensions**: `dim_customer`, `dim_product`, `dim_date`, `dim_store`, `dim_supplier`.
- **Indexed**: All foreign keys and common filter columns for query performance.

### Analytical Queries (`queries.sql`)

20 production-ready OLAP queries demonstrating:
- Window functions (LAG, RANK, PARTITION BY)
- Common Table Expressions (CTEs)
- ROLLUP aggregations
- Seasonal and trend analysis
- Outlier detection

## Results & Impact

- **Unified Reporting**: Consolidated 3 siloed data sources (POS, CRM, Inventory) into one queryable system.
- **Volume**: Processed 500K+ transactions with master data enrichment.
- **Query Performance**: Star schema enables sub-second response for most dashboards.
- **Extensibility**: Modular design allows adding new dimensions (e.g., promotions, geography).

## Limitations & Next Iteration

- **Batch-simulated streaming**: Current implementation simulates streaming via CSV; a production version would use Kafka or a message queue.
- **Single-node**: No distributed processing; would integrate Spark for horizontal scalability.
- **Manual schema evolution**: Future iteration would add schema registry / data catalog.

## Repository Structure

```
├── hybrid_join.py              # HybridJoin ETL engine (Python)
├── Create-DW.sql               # Star schema DDL (MySQL)
├── queries.sql                 # 20 analytical OLAP queries
├── customer_master_data.csv    # Customer dimension source
├── product_master_data.csv     # Product dimension source
├── transactional_data.csv      # Fact table source (25MB)
└── README.md
```

## Tools & Technologies

`Python` `MySQL` `Pandas` `Threading` `SQL` `Star Schema` `ETL` `OLAP`

## How to Run

1. **Prerequisites**: Python 3.7+, MySQL 5.7+, `pip install mysql-connector-python pandas`
2. **Create database**: `mysql -u root -p < Create-DW.sql`
3. **Run ETL**: `python hybrid_join.py` → enter MySQL credentials when prompted.
4. **Run queries**: `mysql -u root -p walmart_dw < queries.sql`

---

*Built by Aimal Khan — Data Engineer & Automation Specialist*
