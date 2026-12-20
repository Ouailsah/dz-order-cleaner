import pandas as pd
import pytest

from clean_orders import main, parse_dates


# ---------- fixtures ----------

@pytest.fixture
def sample_data(tmp_path):
    path = tmp_path / "sample_orders.csv"
    path.write_text(
        "Order ID,Customer Name,CITY,product,Qty,Price (DZD),ORDER_date,Status\n"
        "A1031,NADIA SLIMANI,alger,Sneakers,2,,17-11-26,Confirmed \n"
        "A1043,NADIA SLIMANI,Constantine,Jacket,,1500,2026-11-02,\n"
        "A1034,NADIA SLIMANI,Constantine,Sneakers,3,2500,2026-11-07,confirmed\n"
        "A1006,Yacine Mebarki,Alger,Jacket,,6900,2026-11-10,PENDING\n"
        "A1036,NADIA SLIMANI,Annaba,T-shirt,1,1500,2026-11-30,returned\n"
        "A1016,Sara Khelifi,Constantine,T-shirt,2,4800,2026-11-20,Confirmed \n"
        "A1020,Lina Boudiaf,Alger,Cap,,3200,22-11-26,PENDING\n"
    )
    return path


@pytest.fixture
def cleaned(sample_data):
    main(str(sample_data))
    return pd.read_csv(sample_data.parent / "cleaned_orders.csv")


def get_row(df, order_id):
    return df[df["order_id"] == order_id].iloc[0]


# ---------- parse_dates ----------

def test_parse_dates_handles_mixed_formats(sample_data):
    df = pd.read_csv(sample_data)
    result = parse_dates(df["ORDER_date"])
    assert result.notna().all()
    assert result[0] == pd.Timestamp("2026-11-17")
    assert result[6] == pd.Timestamp("2026-11-22")


def test_parse_dates_unknown_format_gives_nat():
    result = parse_dates(pd.Series(["2024/03/04"]))
    assert pd.isna(result[0])


# ---------- main(): output files ----------

def test_created_files(sample_data):
    main(str(sample_data))
    folder = sample_data.parent
    assert (folder / "cleaned_orders.csv").exists()
    assert (folder / "city_summary.csv").exists()
    assert (folder / "quality_report.txt").exists()


# ---------- main(): cleaning ----------

def test_names_and_cities_are_cleaned(cleaned):
    row = get_row(cleaned, "A1031")
    assert row["customer_name"] == "Nadia Slimani"
    assert row["city"] == "Alger"


def test_status_is_cleaned(cleaned):
    assert get_row(cleaned, "A1031")["status"] == "Confirmed"   # trailing space removed
    assert get_row(cleaned, "A1034")["status"] == "Confirmed"   # lowercase fixed
    assert get_row(cleaned, "A1043")["status"] == "Unknown"     # missing status
    assert get_row(cleaned, "A1006")["status"] == "Pending"     # uppercase fixed


def test_qty_assumed(cleaned):
    assert cleaned["qty_assumed"].tolist() == [False, True, False, True, False, False, True]
    assert (cleaned["qty"] == 1).sum() == 4   # 3 assumed + A1036 which really has qty 1


def test_price_and_total(cleaned):
    assert pd.isna(get_row(cleaned, "A1031")["total_dzd"])   # missing price
    assert get_row(cleaned, "A1043")["total_dzd"] == 1500
    assert get_row(cleaned, "A1034")["total_dzd"] == 7500
    assert get_row(cleaned, "A1006")["total_dzd"] == 6900


def test_needs_review_flags_the_right_rows(cleaned):
    flagged = set(cleaned.loc[cleaned["needs_review"], "order_id"])
    assert flagged == {"A1031", "A1043", "A1006", "A1020"}


# ---------- main(): report and summary ----------

def test_report_contents(sample_data):
    main(str(sample_data))
    report_text = (sample_data.parent / "quality_report.txt").read_text()
    assert "Rows in: 7" in report_text
    assert "Rows out: 7" in report_text
    assert "Duplicate order_ids removed: 0" in report_text
    assert "Dates that could not be parsed: 0" in report_text
    assert "Rows flagged needs_review: 4" in report_text
    assert "Quantities assumed to be 1: 3" in report_text


def test_summary_contents(sample_data):
    main(str(sample_data))
    summary = pd.read_csv(sample_data.parent / "city_summary.csv")
    assert "Alger" in summary["city"].values
    assert "Constantine" in summary["city"].values
    assert "Annaba" in summary["city"].values
    alger = summary[summary["city"] == "Alger"]
    assert alger["total_orders"].sum() == 3
    assert alger["total_dzd"].sum() == 10100


def test_summary_matches_rows_out(sample_data):
    main(str(sample_data))
    summary = pd.read_csv(sample_data.parent / "city_summary.csv")
    assert summary["total_orders"].sum() == 7


# ---------- edge cases with their own small CSVs ----------

def test_identical_duplicates_are_removed(tmp_path):
    path = tmp_path / "dupes.csv"
    path.write_text(
        "Order ID,Customer Name,CITY,product,Qty,Price (DZD),ORDER_date,Status\n"
        "A1,ali,alger,Cap,1,100,2026-11-01,Confirmed\n"
        "A1,ali,alger,Cap,1,100,2026-11-01,Confirmed\n"
    )
    main(str(path))
    report_text = (tmp_path / "quality_report.txt").read_text()
    assert "Rows in: 2" in report_text
    assert "Rows out: 1" in report_text
    assert "Duplicate order_ids removed: 1" in report_text


def test_invalid_date_is_flagged(tmp_path):
    path = tmp_path / "bad_date.csv"
    path.write_text(
        "Order ID,Customer Name,CITY,product,Qty,Price (DZD),ORDER_date,Status\n"
        "A1,ali,alger,Cap,1,100,2026-11-01,Confirmed\n"
        "A2,sara,alger,Cap,1,100,2024/03/04,Confirmed\n"
    )
    main(str(path))
    cleaned = pd.read_csv(tmp_path / "cleaned_orders.csv")
    report_text = (tmp_path / "quality_report.txt").read_text()
    assert not get_row(cleaned, "A1")["needs_review"]
    assert get_row(cleaned, "A2")["needs_review"]
    assert "Dates that could not be parsed: 1" in report_text

def test_missing_column_raises_clear_error(tmp_path):
    path = tmp_path / "no_city.csv"
    path.write_text(
        "Order ID,Customer Name,product,Qty,Price (DZD),ORDER_date,Status\n"
        "A1,ali,Cap,1,100,2026-11-01,Confirmed\n"
    )
    with pytest.raises(ValueError, match="Missing required column.*city"):
        main(str(path))

def test_empty_file_raises_clear_error(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(ValueError, match="Empty CSV file"):
        main(str(path))

def test_header_only_file_is_handled(tmp_path):
    path = tmp_path / "header_only.csv"
    path.write_text(
        "Order ID,Customer Name,CITY,product,Qty,Price (DZD),ORDER_date,Status\n"
    )
    main(str(path))

    report_text = (tmp_path / "quality_report.txt").read_text()
    assert "Rows in: 0" in report_text
    assert "Rows out: 0" in report_text

def test_blank_order_ids_are_kept_and_flagged(tmp_path):
    path = tmp_path / "blank_ids.csv"
    path.write_text(
        "Order ID,Customer Name,CITY,product,Qty,Price (DZD),ORDER_date,Status\n"
        "A1,ali,alger,Cap,1,100,2026-11-01,Confirmed\n"
        ",sara,alger,Cap,1,100,2026-11-02,Confirmed\n"
        ",nadia,oran,Cap,1,100,2026-11-03,Confirmed\n"
    )
    main(str(path))
    cleaned = pd.read_csv(tmp_path / "cleaned_orders.csv")
    report_text = (tmp_path / "quality_report.txt").read_text()
    assert len(cleaned) == 3
    assert cleaned["needs_review"].sum() == 2
    assert "Duplicate order_ids removed: 0" in report_text

def test_blank_order_ids_are_counted_in_summary(tmp_path):
    path = tmp_path / "blank_ids.csv"
    path.write_text(
        "Order ID,Customer Name,CITY,product,Qty,Price (DZD),ORDER_date,Status\n"
        "A1,ali,alger,Cap,1,100,2026-11-01,Confirmed\n"
        ",sara,alger,Cap,1,100,2026-11-02,Confirmed\n"
        ",nadia,oran,Cap,1,100,2026-11-03,Confirmed\n"
    )
    main(str(path))
    summary = pd.read_csv(tmp_path / "city_summary.csv")
    assert summary["total_orders"].sum() == 3