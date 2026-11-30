"""Satu sumber perhitungan KPI, agregasi, dan aturan insight."""

from __future__ import annotations

import re
from collections import Counter

import pandas as pd

LATE_MIN = 20
TARGET = {
    "prep": 15.0,
    "ontime": 90.0,
    "occupancy": 60.0,
    "margin": 55.0,
    "menu_margin": 55.0,
    "rating": 4.0,
    "stock_alert": 4.0,
}

STOPWORDS = set(
    """yang dan di ke dari untuk dengan ini itu saya kami sudah tidak ada sangat juga atau tapi
    karena saat ketika pada akan masih hanya lebih bisa agar oleh dalam adalah dan itu nya
    banget aja gak nggak udah juga para para suatu sebagai jika maka namun tetapi namun
    cukup sedikit beberapa saat datang area perlu dibersihkan menu makanan minuman rasanya
    agak penyajian porsi porsinya banyak pilihan harga tempat""".split()
)


MONTHS_ID = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun", 7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}


def _rp(value: float) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


def _id_date(value) -> str:
    return f"{value.day} {MONTHS_ID[value.month]}"


def completed(orders: pd.DataFrame) -> pd.DataFrame:
    return orders[orders["order_status"] == "Selesai"].copy()


def _div(a: float, b: float) -> float:
    return float(a) / float(b) if b else 0.0


def filter_data(
    data: dict[str, pd.DataFrame],
    start=None,
    end=None,
    branches: list[str] | None = None,
    channels: list[str] | None = None,
) -> dict[str, pd.DataFrame]:
    orders = data["orders"]
    mask = pd.Series(True, index=orders.index)
    if start is not None:
        mask &= orders["order_date_ts"] >= pd.Timestamp(start)
    if end is not None:
        mask &= orders["order_date_ts"] <= pd.Timestamp(end)
    if branches:
        mask &= orders["branch_id"].isin(branches)
    if channels:
        mask &= orders["channel"].isin(channels)

    filtered_orders = orders[mask].copy()
    order_ids = set(filtered_orders["order_id"])
    out = dict(data)
    out["orders"] = filtered_orders
    out["order_items"] = data["order_items"][data["order_items"]["order_id"].isin(order_ids)].copy()
    out["feedback"] = data["feedback"][data["feedback"]["order_id"].isin(order_ids)].copy()
    if branches:
        out["inventory"] = data["inventory"][data["inventory"]["branch_id"].isin(branches)].copy()
        out["tables"] = data["tables"][data["tables"]["branch_id"].isin(branches)].copy()
        out["branches"] = data["branches"][data["branches"]["branch_id"].isin(branches)].copy()
        out["staff"] = data["staff"][data["staff"]["branch_id"].isin(branches)].copy()
    return out


def compute_kpis(data: dict[str, pd.DataFrame]) -> dict[str, float | int | str]:
    orders = data["orders"]
    done = completed(orders)
    items = data["order_items"]
    items_done = items[items["order_id"].isin(done["order_id"])]
    n_days = max(1, orders["order_date"].nunique())
    n_orders = len(done)

    revenue = float(done["total_amount"].sum())
    food_cost = float(items_done["line_food_cost"].sum())
    gross_profit = revenue - food_cost
    margin_pct = _div(gross_profit, revenue) * 100

    late = int((done["preparation_time_min"] > LATE_MIN).sum())
    late_pct = _div(late, n_orders) * 100
    dine = done[done["channel"] == "Dine-in"]
    table_days = int(dine.drop_duplicates(["order_date", "table_id"]).shape[0]) if len(dine) else 0
    active_tables = len(data["tables"])
    seats = float(data["tables"]["seat_capacity"].sum())
    occupancy_pct = _div(table_days, active_tables * n_days) * 100
    seat_occupancy_pct = _div(dine["customer_count"].sum(), seats * n_days) * 100

    fb = data["feedback"][data["feedback"]["order_id"].isin(done["order_id"])]
    rating = float(fb["rating"].mean()) if len(fb) else 0.0
    positive_share = float((fb["rating"] >= 4).mean() * 100) if len(fb) else 0.0

    inv = data["inventory"].copy()
    inv["value"] = inv["current_stock"] * inv["unit_cost"]
    inv_value = float(inv["value"].sum())
    alert = inv[inv["stock_status"] != "Aman"]
    alert_value = float(alert["value"].sum())
    critical = inv[inv["stock_status"] == "Kritis"]
    low = inv[inv["stock_status"] == "Menipis"]

    discount_orders = int((done["discount"] > 0).sum())
    peak_counts = done["hour"].value_counts()
    peak_hour = int(peak_counts.idxmax()) if len(peak_counts) else 0
    peak_orders = int(peak_counts.max()) if len(peak_counts) else 0

    return {
        "revenue": revenue,
        "orders": n_orders,
        "cancelled": len(orders) - n_orders,
        "cancel_pct": _div(len(orders) - n_orders, len(orders)) * 100,
        "aov": _div(revenue, n_orders),
        "food_cost": food_cost,
        "gross_profit": gross_profit,
        "margin_pct": margin_pct,
        "avg_prep": float(done["preparation_time_min"].mean()) if n_orders else 0.0,
        "median_prep": float(done["preparation_time_min"].median()) if n_orders else 0.0,
        "late": late,
        "late_pct": late_pct,
        "ontime_pct": 100 - late_pct if n_orders else 0.0,
        "table_days": table_days,
        "active_tables": active_tables,
        "n_days": n_days,
        "occupancy_pct": occupancy_pct,
        "seat_occupancy_pct": seat_occupancy_pct,
        "dine_orders": len(dine),
        "rating": rating,
        "positive_share": positive_share,
        "n_feedback": len(fb),
        "inv_value": inv_value,
        "inv_alert_value": alert_value,
        "inv_alert_pct": _div(alert_value, inv_value) * 100,
        "critical_count": len(critical),
        "low_count": len(low),
        "discount_total": float(done["discount"].sum()),
        "discount_orders": discount_orders,
        "discount_pct": _div(discount_orders, n_orders) * 100,
        "peak_hour": peak_hour,
        "peak_orders": peak_orders,
        "customers": int(done["customer_count"].sum()),
        "items_per_order": _div(len(items_done), n_orders),
    }


def daily_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    orders = data["orders"]
    done = completed(orders)
    items = data["order_items"]
    item_done = items[items["order_id"].isin(done["order_id"])].merge(
        done[["order_id", "order_date_ts"]], on="order_id"
    )
    daily = (
        done.groupby("order_date_ts")
        .agg(orders=("order_id", "count"), revenue=("total_amount", "sum"), prep=("preparation_time_min", "mean"))
        .reset_index()
    )
    cost = item_done.groupby("order_date_ts")["line_food_cost"].sum().reset_index(name="food_cost")
    daily = daily.merge(cost, on="order_date_ts", how="left")
    date_range = pd.date_range(orders["order_date_ts"].min(), orders["order_date_ts"].max(), freq="D")
    daily = daily.set_index("order_date_ts").reindex(date_range).fillna({"orders": 0, "revenue": 0, "food_cost": 0})
    daily.index.name = "order_date_ts"
    daily = daily.reset_index()
    daily["food_cost"] = daily["food_cost"].fillna(0)
    daily["prep"] = daily["prep"].fillna(0)
    daily["order_date"] = daily["order_date_ts"].dt.date
    daily["day_name"] = daily["order_date_ts"].dt.day_name()
    daily["gross_profit"] = daily["revenue"] - daily["food_cost"]
    daily["aov"] = daily.apply(lambda r: _div(r["revenue"], r["orders"]), axis=1)
    late = (
        done.assign(late=done["preparation_time_min"] > LATE_MIN)
        .groupby("order_date_ts")["late"]
        .mean()
        .mul(100)
        .reset_index(name="late_pct")
    )
    daily = daily.merge(late, on="order_date_ts", how="left").fillna({"late_pct": 0})
    return daily


def hourly_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    hourly = (
        done.groupby("hour")
        .agg(
            orders=("order_id", "count"),
            revenue=("total_amount", "sum"),
            prep=("preparation_time_min", "mean"),
        )
        .reset_index()
    )
    hourly["late"] = done.assign(late=done["preparation_time_min"] > LATE_MIN).groupby("hour")["late"].sum().values
    hourly["late_pct"] = (hourly["late"] / hourly["orders"] * 100).round(1)
    return hourly


def dow_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow = (
        done.groupby("day_name")
        .agg(orders=("order_id", "count"), revenue=("total_amount", "sum"), prep=("preparation_time_min", "mean"))
        .reindex(order)
        .reset_index()
    )
    dow["label"] = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    return dow


def branch_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    orders = data["orders"]
    done = completed(orders)
    n_days = max(1, orders["order_date"].nunique())
    branches = data["branches"]
    rows = []
    for _, br in branches.iterrows():
        sub = done[done["branch_id"] == br["branch_id"]]
        items = data["order_items"]
        items_sub = items[items["order_id"].isin(sub["order_id"])]
        fb = data["feedback"][data["feedback"]["order_id"].isin(sub["order_id"])]
        tables = data["tables"][data["tables"]["branch_id"] == br["branch_id"]]
        dine = sub[sub["channel"] == "Dine-in"]
        table_days = dine.drop_duplicates(["order_date", "table_id"]).shape[0] if len(dine) else 0
        revenue = float(sub["total_amount"].sum())
        food_cost = float(items_sub["line_food_cost"].sum())
        rows.append(
            {
                "branch_id": br["branch_id"],
                "branch_name": br["branch_name"],
                "short_name": br["branch_name"].split(" - ")[-1],
                "district": br["district"],
                "revenue": revenue,
                "orders": len(sub),
                "food_cost": food_cost,
                "gross_profit": revenue - food_cost,
                "margin_pct": _div(revenue - food_cost, revenue) * 100,
                "aov": _div(revenue, len(sub)),
                "prep": float(sub["preparation_time_min"].mean()) if len(sub) else 0.0,
                "late_pct": _div((sub["preparation_time_min"] > LATE_MIN).sum(), len(sub)) * 100,
                "rating": float(fb["rating"].mean()) if len(fb) else 0.0,
                "customers": int(sub["customer_count"].sum()),
                "occupancy_pct": _div(table_days, len(tables) * n_days) * 100,
                "seats": int(tables["seat_capacity"].sum()),
                "active_tables": len(tables),
            }
        )
    out = pd.DataFrame(rows)
    out["share_pct"] = out["revenue"] / out["revenue"].sum() * 100
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def channel_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    fb = data["feedback"]
    ch = (
        done.groupby("channel")
        .agg(orders=("order_id", "count"), revenue=("total_amount", "sum"), prep=("preparation_time_min", "mean"))
        .reset_index()
    )
    ch["late_pct"] = done.assign(late=done["preparation_time_min"] > LATE_MIN).groupby("channel")["late"].mean().mul(100).values
    ch["aov"] = ch["revenue"] / ch["orders"]
    ch["share_pct"] = ch["revenue"] / ch["revenue"].sum() * 100
    fb_ch = fb.merge(done[["order_id", "channel"]], on="order_id")
    ch["rating"] = ch["channel"].map(fb_ch.groupby("channel")["rating"].mean()).fillna(0)
    return ch.sort_values("revenue", ascending=False).reset_index(drop=True)


def payment_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    pay = (
        done.groupby("payment_method")
        .agg(orders=("order_id", "count"), revenue=("total_amount", "sum"))
        .reset_index()
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    pay["share_pct"] = pay["revenue"] / pay["revenue"].sum() * 100
    return pay


def discount_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    df = done.copy()
    df["discount_pct"] = (df["discount"] / df["subtotal"] * 100).round(0).astype(int)
    out = (
        df.groupby("discount_pct")
        .agg(orders=("order_id", "count"), discount=("discount", "sum"), revenue=("total_amount", "sum"))
        .reset_index()
        .sort_values("discount_pct")
    )
    out["label"] = out["discount_pct"].map(lambda v: "Tanpa diskon" if v == 0 else f"Diskon {v}%")
    return out


def menu_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    items = data["order_items"]
    it = items[items["order_id"].isin(done["order_id"])].merge(
        data["menu"][["menu_id", "menu_name", "category", "selling_price", "food_cost", "gross_margin_pct"]],
        on="menu_id",
        how="left",
    )
    grp = (
        it.groupby(["menu_id", "menu_name", "category", "selling_price", "food_cost", "gross_margin_pct"])
        .agg(
            qty=("quantity", "sum"),
            revenue=("line_total", "sum"),
            food_cost_total=("line_food_cost", "sum"),
            orders=("order_id", "nunique"),
        )
        .reset_index()
    )
    grp["profit"] = grp["revenue"] - grp["food_cost_total"]
    grp["margin_pct"] = grp.apply(lambda r: _div(r["profit"], r["revenue"]) * 100, axis=1)
    grp["penetration_pct"] = grp["orders"] / max(1, len(done)) * 100
    grp["aov"] = grp["revenue"] / grp["orders"]
    return grp.sort_values("qty", ascending=False).reset_index(drop=True)


def category_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    menus = menu_summary(data)
    cat = (
        menus.groupby("category")
        .agg(qty=("qty", "sum"), revenue=("revenue", "sum"), profit=("profit", "sum"), menus=("menu_id", "nunique"))
        .reset_index()
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    cat["share_pct"] = cat["revenue"] / cat["revenue"].sum() * 100
    cat["margin_pct"] = cat["profit"] / cat["revenue"] * 100
    return cat


def table_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    orders = data["orders"]
    done = completed(orders)
    n_days = max(1, orders["order_date"].nunique())
    dine = done[done["channel"] == "Dine-in"]
    used = dine.drop_duplicates(["order_date", "table_id"]).groupby("table_id").size().reset_index(name="days_used")
    tbl = data["tables"].merge(used, on="table_id", how="left").fillna({"days_used": 0})
    tbl["days_used"] = tbl["days_used"].astype(int)
    tbl["util_pct"] = tbl["days_used"] / n_days * 100
    rev = dine.groupby("table_id").agg(revenue=("total_amount", "sum"), orders=("order_id", "count"), guests=("customer_count", "sum")).reset_index()
    tbl = tbl.merge(rev, on="table_id", how="left").fillna({"revenue": 0, "orders": 0, "guests": 0})
    tbl["revenue_per_seat"] = tbl["revenue"] / tbl["seat_capacity"]
    names = data["branches"].set_index("branch_id")["branch_name"].str.split(" - ").str[-1]
    tbl["branch_short"] = tbl["branch_id"].map(names)
    return tbl.sort_values(["util_pct", "revenue"], ascending=False).reset_index(drop=True)


def inventory_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    inv = data["inventory"].copy()
    inv["value"] = inv["current_stock"] * inv["unit_cost"]
    inv["ratio"] = inv.apply(lambda r: _div(r["current_stock"], r["minimum_stock"]), axis=1)
    inv["restock_qty"] = (inv["minimum_stock"] * 1.5 - inv["current_stock"]).clip(lower=0).round(2)
    inv["restock_cost"] = (inv["restock_qty"] * inv["unit_cost"]).round(0)
    inv["status_order"] = inv["stock_status"].map({"Kritis": 0, "Menipis": 1, "Aman": 2}).fillna(3)
    names = data["branches"].set_index("branch_id")["branch_name"].str.split(" - ").str[-1]
    inv["branch_short"] = inv["branch_id"].map(names)
    return inv.sort_values(["status_order", "ratio"]).reset_index(drop=True)


def feedback_summary(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame | float]:
    done = completed(data["orders"])
    fb = data["feedback"][data["feedback"]["order_id"].isin(done["order_id"])].copy()
    joined = fb.merge(done[["order_id", "branch_id", "channel", "preparation_time_min"]], on="order_id")
    dist = fb["rating"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0).reset_index()
    dist.columns = ["rating", "count"]
    dist["share_pct"] = dist["count"] / max(1, len(fb)) * 100
    by_branch = joined.groupby("branch_id").agg(rating=("rating", "mean"), n=("rating", "count")).reset_index()
    by_channel = joined.groupby("channel").agg(rating=("rating", "mean"), n=("rating", "count")).reset_index()
    joined["late"] = joined["preparation_time_min"] > LATE_MIN
    by_late = joined.groupby("late").agg(rating=("rating", "mean"), n=("rating", "count")).reset_index()
    positive = fb[fb["rating"] >= 4]
    negative = fb[fb["rating"] <= 3].sort_values("rating")
    return {
        "avg": float(fb["rating"].mean()) if len(fb) else 0.0,
        "n": len(fb),
        "distribution": dist,
        "by_branch": by_branch,
        "by_channel": by_channel,
        "by_late": by_late,
        "corr_prep": float(joined["rating"].corr(joined["preparation_time_min"])) if len(joined) > 2 else 0.0,
        "positive_share": float((fb["rating"] >= 4).mean() * 100) if len(fb) else 0.0,
        "negative": negative,
        "positive": positive,
        "reviews": fb.sort_values("feedback_datetime", ascending=False),
    }


def word_frequencies(data: dict[str, pd.DataFrame], top_n: int = 25) -> pd.DataFrame:
    done = completed(data["orders"])
    fb = data["feedback"][data["feedback"]["order_id"].isin(done["order_id"])]
    text = " ".join(fb["review_text"].astype(str)).lower()
    words = [w for w in re.findall(r"[a-z]+", text) if w not in STOPWORDS and len(w) > 2]
    counts = Counter(words).most_common(top_n)
    return pd.DataFrame(counts, columns=["word", "count"])


def staff_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    done = completed(data["orders"])
    staff = data["staff"]
    rows = done.groupby("staff_id").agg(orders=("order_id", "count"), revenue=("total_amount", "sum"), prep=("preparation_time_min", "mean")).reset_index()
    out = staff.merge(rows, on="staff_id", how="left").fillna({"orders": 0, "revenue": 0, "prep": 0})
    out["aov"] = out.apply(lambda r: _div(r["revenue"], r["orders"]), axis=1)
    names = data["branches"].set_index("branch_id")["branch_name"].str.split(" - ").str[-1]
    out["branch_short"] = out["branch_id"].map(names)
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def build_insights(data: dict[str, pd.DataFrame]) -> list[dict[str, str]]:
    k = compute_kpis(data)
    menus = menu_summary(data)
    inv = inventory_summary(data)
    branches = branch_summary(data)

    insights: list[dict[str, str]] = []

    if k["critical_count"]:
        items = inv[inv["stock_status"] == "Kritis"]
        detail = "; ".join(
            f"{r.ingredient_name} di {r.branch_short} ({r.current_stock:g} {r.unit} / min {r.minimum_stock:g})"
            for r in items.itertuples()
        )
        insights.append(
            {
                "level": "danger",
                "judul": f"Stok kritis: {k['critical_count']} catatan bahan di bawah minimum",
                "isi": detail,
                "saran": "Buat purchase order hari ini dan naikkan frekuensi cek stok menjadi dua kali sehari.",
            }
        )
    if k["late_pct"] > 10:
        insights.append(
            {
                "level": "danger",
                "judul": f"Keterlambatan tinggi: {k['late']} pesanan ({k['late_pct']:.1f}%) melewati 20 menit",
                "isi": f"Rata-rata waktu persiapan {k['avg_prep']:.1f} menit dari target {TARGET['prep']:.0f} menit.",
                "saran": "Tambah kapasitas dapur dan runner pada pukul 19.00–21.00, lalu evaluasi urutan tiket pesanan.",
            }
        )
    elif k["avg_prep"] > TARGET["prep"]:
        insights.append(
            {
                "level": "warning",
                "judul": f"Rata-rata persiapan {k['avg_prep']:.1f} menit (target ≤{TARGET['prep']:.0f})",
                "isi": "Waktu persiapan masih di atas target meski tingkat keterlambatan terkendali.",
                "saran": "Siapkan bahan potong dan bumbu sebelum jam sibuk; tinjau kembali beban satu juru masak per cabang.",
            }
        )

    low_margin = menus[menus["margin_pct"] < TARGET["menu_margin"]].sort_values("margin_pct")
    if len(low_margin):
        names = ", ".join(f"{r.menu_name} ({r.margin_pct:.1f}%)" for r in low_margin.itertuples())
        insights.append(
            {
                "level": "warning",
                "judul": f"{len(low_margin)} menu bermargin di bawah {TARGET['menu_margin']:.0f}%",
                "isi": names,
                "saran": "Negosiasikan harga bahan atau sesuaikan porsi/harga jual; jaga margin kotor minimal 55%.",
            }
        )

    if k["low_count"]:
        items = inv[inv["stock_status"] == "Menipis"]
        detail = ", ".join(f"{r.ingredient_name} ({r.branch_short})" for r in items.itertuples())
        insights.append(
            {
                "level": "warning",
                "judul": f"{k['low_count']} bahan berstatus menipis",
                "isi": detail,
                "saran": "Jadwalkan restock dalam 2–3 hari agar tidak berubah menjadi kritis pada akhir pekan.",
            }
        )
    if k["inv_alert_pct"] > TARGET["stock_alert"]:
        insights.append(
            {
                "level": "warning",
                "judul": f"Nilai stok berisiko {k['inv_alert_pct']:.1f}% dari total inventaris",
                "isi": f"{_rp(k['inv_alert_value'])} dari {_rp(k['inv_value'])} berada pada status menipis/kritis.",
                "saran": "Prioritaskan pembelian bahan berisiko dan kurangi pembelian bahan yang masih aman.",
            }
        )
    if k["occupancy_pct"] < TARGET["occupancy"]:
        insights.append(
            {
                "level": "warning",
                "judul": f"Okupansi meja {k['occupancy_pct']:.1f}% (target {TARGET['occupancy']:.0f}%)",
                "isi": f"{k['table_days']} meja-hari terpakai dari {k['active_tables'] * k['n_days']} meja-hari tersedia.",
                "saran": "Dorong kunjungan pada hari kerja melalui promo jam 16.00–18.00 dan optimalkan meja berkapasitas besar.",
            }
        )
    if k["margin_pct"] >= TARGET["margin"]:
        insights.append(
            {
                "level": "success",
                "judul": f"Margin kotor {k['margin_pct']:.1f}% di atas target {TARGET['margin']:.0f}%",
                "isi": f"Laba kotor {_rp(k['gross_profit'])} dari revenue {_rp(k['revenue'])}.",
                "saran": "Pertahankan komposisi menu berbiaya rendah; tinjau ulang harga bahan setiap awal bulan.",
            }
        )
    if k["rating"] >= TARGET["rating"]:
        insights.append(
            {
                "level": "success",
                "judul": f"Kepuasan pelanggan {k['rating']:.2f}/5 (target ≥{TARGET['rating']:.1f})",
                "isi": f"{k['n_feedback']} ulasan; {k['positive_share']:.0f}% memberi rating 4–5.",
                "saran": "Pertahankan kecepatan penyajian dan keramahan; tindak lanjuti ulasan 2–3 bintang secara berkala.",
            }
        )
    if k["discount_pct"] > 15:
        insights.append(
            {
                "level": "info",
                "judul": f"Diskon dipakai pada {k['discount_pct']:.1f}% pesanan",
                "isi": f"Total diskon {_rp(k['discount_total'])}; mayoritas 5% dan 10%.",
                "saran": "Ukur dampak diskon terhadap kenaikan jumlah pesanan sebelum memperluas program promo.",
            }
        )
    if k["peak_hour"]:
        insights.append(
            {
                "level": "info",
                "judul": f"Jam puncak pukul {k['peak_hour']:.0f}.00 ({k['peak_orders']} pesanan)",
                "isi": "Beban tertinggi bergeser ke pukul 19.00–21.00 dan bertepatan dengan keterlambatan terbanyak.",
                "saran": "Pastikan semua stasiun terisi satu jam sebelum jam puncak dan siapkan bahan baku tambahan.",
            }
        )

    order = {"danger": 0, "warning": 1, "success": 2, "info": 3}
    return sorted(insights, key=lambda i: order.get(i["level"], 9))


def build_answers(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    k = compute_kpis(data)
    daily = daily_summary(data)
    hourly = hourly_summary(data)
    branches = branch_summary(data)
    ch = channel_summary(data)
    menus = menu_summary(data)
    cat = category_summary(data)
    inv = inventory_summary(data)
    fb = feedback_summary(data)
    tables = table_summary(data)
    pay = payment_summary(data)
    low_margin = menus.sort_values("margin_pct").head(1).iloc[0]
    top_rev = menus.sort_values("revenue", ascending=False).head(1).iloc[0]
    top_qty = menus.sort_values("qty", ascending=False).head(1).iloc[0]
    best_day = daily.loc[daily["revenue"].idxmax()]
    worst_day = daily.loc[daily["revenue"].idxmin()]
    crit = inv[inv["stock_status"] == "Kritis"]
    low = inv[inv["stock_status"] == "Menipis"]
    busiest = tables.iloc[0]
    quietest = tables.iloc[-1]
    rows = [
        ("PB-01", "Tren revenue harian", f"Total {_rp(k['revenue'])}; tertinggi {_id_date(best_day['order_date'])} ({_rp(best_day['revenue'])}), terendah {_id_date(worst_day['order_date'])} ({_rp(worst_day['revenue'])})."),
        ("PB-02", "Jam puncak", f"Pukul {k['peak_hour']:.0f}.00 dengan {k['peak_orders']} pesanan; rata-rata persiapan pada jam sibuk {hourly[hourly['hour'].between(19, 21)]['prep'].mean():.1f} menit."),
        ("PB-03", "Menu dan kategori", f"Terlaris {top_qty['menu_name']} ({top_qty['qty']:.0f} porsi); revenue tertinggi {top_rev['menu_name']} ({_rp(top_rev['revenue'])}); kategori terbesar {cat.iloc[0]['category']} ({cat.iloc[0]['share_pct']:.1f}%)."),
        ("PB-04", "Kinerja cabang", f"{branches.iloc[0]['short_name']} memimpin dengan {_rp(branches.iloc[0]['revenue'])} ({branches.iloc[0]['share_pct']:.1f}%); selisih dengan cabang terakhir {_rp(branches.iloc[0]['revenue'] - branches.iloc[-1]['revenue'])}."),
        ("PB-05", "Channel dan pembayaran", f"Dine-in {ch.loc[ch.channel == 'Dine-in', 'share_pct'].iloc[0]:.1f}% revenue; QRIS {pay.iloc[0]['share_pct']:.1f}% dan Tunai {pay[pay.payment_method == 'Tunai']['share_pct'].iloc[0]:.1f}%."),
        ("PB-06", "Waktu persiapan", f"Rata-rata {k['avg_prep']:.1f} menit (median {k['median_prep']:.0f}); channel tercepat {ch.sort_values('prep').iloc[0]['channel']} ({ch.sort_values('prep').iloc[0]['prep']:.1f} menit)."),
        ("PB-07", "Keterlambatan", f"{k['late']} pesanan ({k['late_pct']:.1f}%) melewati 20 menit; {hourly.loc[hourly['late'].idxmax(), 'hour']:.0f}.00 adalah jam dengan keterlambatan terbanyak."),
        ("PB-08", "Okupansi meja", f"{k['occupancy_pct']:.1f}% meja-hari terpakai; kursi terpakai {k['seat_occupancy_pct']:.1f}%; meja tersibuk {busiest['table_id']} ({busiest['util_pct']:.1f}%)."),
        ("PB-09", "Stok bahan", f"{k['critical_count']} kritis dan {k['low_count']} menipis; nilai berisiko {_rp(k['inv_alert_value'])} ({k['inv_alert_pct']:.1f}%)."),
        ("PB-10", "Beban staf", f"Rata-rata {k['orders'] / max(1, len(data['staff'])):.0f} pesanan per pegawai; revenue tertinggi pada kasir/juru masak cabang {branches.iloc[0]['short_name']}."),
        ("PB-11", "Diskon", f"{k['discount_orders']} pesanan ({k['discount_pct']:.1f}%) memakai diskon; total {_rp(k['discount_total'])}."),
        ("PB-12", "Margin menu", f"Margin kotor {k['margin_pct']:.1f}%; margin menu terendah {low_margin['menu_name']} ({low_margin['margin_pct']:.1f}%)."),
        ("PB-13", "Harga vs margin", f"Korelasi harga jual dan margin {menus['selling_price'].corr(menus['margin_pct']):.2f}; harga tinggi tidak otomatis bermargin tinggi."),
        ("PB-14", "Kepuasan pelanggan", f"Rating {fb['avg']:.2f}/5 dari {fb['n']} ulasan; {fb['positive_share']:.1f}% rating 4–5; korelasi dengan waktu persiapan {fb['corr_prep']:.2f}."),
    ]
    return pd.DataFrame(rows, columns=["kode", "topik", "jawaban"])