"""Pemuatan dan pembersihan dataset Angkringan Senja."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"

TABLES = [
    "orders",
    "order_items",
    "menu",
    "menu_cost",
    "branches",
    "inventory",
    "tables",
    "feedback",
    "staff",
]


def _read_table(directory: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(directory / f"{name}.csv", encoding="utf-8-sig")


def _prepare_orders(orders: pd.DataFrame) -> pd.DataFrame:
    df = orders.copy()
    df["order_datetime"] = pd.to_datetime(df["order_datetime"])
    df["order_date_ts"] = pd.to_datetime(df["order_date"])
    df["order_date"] = df["order_date_ts"].dt.date
    df["hour"] = df["order_datetime"].dt.hour
    df["day_name"] = df["order_datetime"].dt.day_name()
    df["day_index"] = df["order_datetime"].dt.dayofweek
    df["is_weekend"] = df["day_index"] >= 5
    df["is_late"] = df["preparation_time_min"] > 20
    df["table_id"] = df["table_id"].fillna("").replace("", "-")
    return df


def _prepare_items(items: pd.DataFrame) -> pd.DataFrame:
    df = items.copy()
    df["order_item_id"] = df["order_item_id"].astype(str)
    return df


def load_tables(directory: Path | str = CLEAN_DIR) -> dict[str, pd.DataFrame]:
    directory = Path(directory)
    if not (directory / "orders.csv").exists():
        directory = RAW_DIR
    data = {name: _read_table(directory, name) for name in TABLES}
    data["orders"] = _prepare_orders(data["orders"])
    data["order_items"] = _prepare_items(data["order_items"])
    return data


def load_raw() -> dict[str, pd.DataFrame]:
    return load_tables(RAW_DIR)


def load_clean() -> dict[str, pd.DataFrame]:
    return load_tables(CLEAN_DIR)


def clean_and_save() -> dict[str, int | float]:
    """Validasi data mentah, terapkan aturan pembersihan, simpan ke data/clean."""
    data = load_raw()
    orders = data["orders"].copy()
    items = data["order_items"].copy()
    menu = data["menu"].drop_duplicates(subset=["menu_id"], keep="first")
    branches = data["branches"].drop_duplicates(subset=["branch_id"], keep="first")
    inventory = data["inventory"].drop_duplicates(subset=["inventory_id"], keep="first")
    tables = data["tables"].drop_duplicates(subset=["table_id"], keep="first")
    feedback = data["feedback"].drop_duplicates(subset=["feedback_id"], keep="first")
    staff = data["staff"].drop_duplicates(subset=["staff_id"], keep="first")
    menu_cost = data["menu_cost"].drop_duplicates(subset=["menu_id"], keep="first")

    raw_orders = len(orders)
    raw_items = len(items)
    dup_orders = int(orders.duplicated(subset=["order_id"]).sum())
    dup_items = int(items.duplicated().sum())
    orders = orders.drop_duplicates(subset=["order_id"], keep="first").copy()
    items = items.drop_duplicates().copy()

    missing_table = int(orders["table_id"].eq("-").sum())
    orders["table_id"] = orders["table_id"].replace("-", "")
    orders.loc[orders["table_id"].eq("") & orders["channel"].eq("Takeaway"), "table_id"] = "TAKEAWAY"
    orders.loc[orders["table_id"].eq("") & orders["channel"].eq("Delivery"), "table_id"] = "DELIVERY"

    outlier_prep = int((orders["preparation_time_min"] > 60).sum())
    orders = orders[orders["preparation_time_min"] <= 60].copy()

    items = items[items["order_id"].isin(orders["order_id"])].copy()
    items["check_total"] = items["quantity"] * items["unit_price"]
    mismatch_total = int((items["check_total"] != items["line_total"]).sum())
    items["line_total"] = items["check_total"]
    items["check_cost"] = items["quantity"] * items["unit_food_cost"]
    mismatch_cost = int((items["check_cost"] != items["line_food_cost"]).sum())
    items["line_food_cost"] = items["check_cost"]
    items = items.drop(columns=["check_total", "check_cost"])

    feedback = feedback[feedback["order_id"].isin(orders["order_id"])].copy()

    orders_check = (
        orders["total_amount"]
        - (orders["subtotal"] - orders["discount"] + orders["tax"] + orders["service_charge"])
    ).abs()
    mismatch_amount = int((orders_check > 1).sum())

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    clean_tables = {
        "orders": orders,
        "order_items": items,
        "menu": menu,
        "menu_cost": menu_cost,
        "branches": branches,
        "inventory": inventory,
        "tables": tables,
        "feedback": feedback,
        "staff": staff,
    }
    for name, frame in clean_tables.items():
        frame.to_csv(CLEAN_DIR / f"{name}.csv", index=False, encoding="utf-8")

    return {
        "raw_orders": raw_orders,
        "clean_orders": len(orders),
        "raw_items": raw_items,
        "clean_items": len(items),
        "duplicate_orders": dup_orders,
        "duplicate_items": dup_items,
        "missing_table": missing_table,
        "outlier_prep": outlier_prep,
        "mismatch_line_total": mismatch_total,
        "mismatch_food_cost": mismatch_cost,
        "mismatch_total_amount": mismatch_amount,
        "cancelled": int((orders["order_status"] != "Selesai").sum()),
        "clean_feedback": len(feedback),
    }


if __name__ == "__main__":
    print(clean_and_save())