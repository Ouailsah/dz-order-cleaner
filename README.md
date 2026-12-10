# DZ E-Commerce Order & Lead Data Cleaner

An automated Python & Pandas data-cleaning pipeline built to standardize messy Cash-on-Delivery (COD) order exports and prospect lists.

## What It Solves
Raw e-commerce and CRM CSV exports often suffer from duplicate entries, mixed date formats, inconsistent capitalization, and missing values. This pipeline transforms raw exports into an analysis-ready dataset and generates a city-level revenue summary.

## Pipeline Steps
1. **Header Normalization:** Converts messy headers into clean `snake_case`.
2. **Deduplication:** Removes duplicate `order_id` records to prevent double-shipping and revenue distortion.
3. **Text & Status Standardization:** Strips whitespace, normalizes names/cities to Title Case, and labels missing statuses as `Unknown`.
4. **Date Parsing:** Unifies mixed date formats (`DD-MM-YY`, `YYYY-MM-DD`, `Mon DD, YYYY`) into ISO `YYYY-MM-DD`.
5. **Validation & Revenue Calculation:** Imputes missing quantities, flags rows with missing prices (`needs_review = True`), and computes `total_dzd`.
6. **Aggregation:** Outputs a `city` × `status` summary table sorted by total revenue.

## Usage
```bash
pip install pandas
python clean_orders.py
```
