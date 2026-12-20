# DZ E-Commerce Order Cleaner

Cleans messy Cash-on-Delivery (COD) order exports with Python and Pandas.
It removes duplicates, fixes dates and text, flags rows that need a human check, and writes a city-level summary and a quality report.

## Usage

```
pip install -r requirements.txt
python clean_orders.py raw_orders.csv
```

Outputs are saved next to the input file:

- `cleaned_orders.csv`: cleaned data
- `city_summary.csv`: orders and revenue by city and status
- `quality_report.txt`: rows in/out, duplicates removed, flagged rows, missing values

## Running the tests

```
pip install -r requirements.txt
pytest
```

The tests cover date parsing, text cleaning, missing quantities and prices, duplicate removal, the quality report and city summary, and edge cases (empty file, header-only file, missing columns, invalid dates).

## Input columns

`Order ID, Customer Name, City, Product, Qty, Price (DZD), Order Date, Status`

Headers are normalized, so capitalization and spaces don't matter.

Required columns: `order_id, customer_name, city, status, order_date, qty, price_dzd`

## What it does

1. Normalizes headers to snake_case
2. Removes duplicate `order_id` rows (keeps the first)
3. Trims text, applies Title Case to names and cities, sets a missing status to "Unknown"
4. Parses dates in these formats: `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YY`, `Mon DD, YYYY`
5. Fills a missing quantity with 1 and marks it in `qty_assumed`
6. Sets `needs_review` when the price is missing, the quantity was assumed, or the date is unreadable
7. Computes `total_dzd = qty * price_dzd`

## Example

| Before | After |
|---|---|
| `NADIA SLIMANI`, `alger`, `17-11-26`, `Confirmed ` | `Nadia Slimani`, `Alger`, `2026-11-17`, `Confirmed` |
| Qty blank | `qty = 1`, `qty_assumed = True` |
| Price blank | `total_dzd` empty, `needs_review = True` |

## Errors

- An empty file stops with `Empty CSV file`
- A file missing a required column stops with `Missing required column(s): ...`

## Assumptions and limits

- Dates with a slash or dash are read as day first
- Two-digit years are read as 2000-2068 for 00-68 and 1969-1999 for 69-99
- Rows with the same non-blank `order_id` are treated as duplicates, and only the first is kept, even if the other rows have different quantities or prices
- Rows with a blank `order_id` are kept and flagged `needs_review`
- Rows with a missing city are kept in `cleaned_orders.csv` but do not appear in `city_summary.csv`
- Missing prices are not guessed and are left out of revenue totals
- The original file is never changed

## Sample data

`raw_orders.csv` is synthetic. No real customer data is included.