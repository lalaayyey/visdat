from __future__ import annotations

import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import charts, load
from src import metrics as M

LOGO = ROOT / "assets" / "logo.png"

st.set_page_config(
    page_title="Angkringan Senja · Dashboard",
    page_icon=str(LOGO) if LOGO.exists() else "A",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', 'Segoe UI', sans-serif; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px; }
[data-testid="stSidebar"] { background: #FBF6EC; border-right: 1px solid #ECE3D2; }
[data-testid="stSidebar"] .block-container { padding-top: 1.4rem; }
.page-head h1 { font-family: Georgia, 'Times New Roman', serif; color: #1F3A5F; font-size: 2rem; margin: 0 0 .15rem 0; letter-spacing: -.02em; }
.page-head p { color: #6C757D; margin: 0 0 1.1rem 0; font-size: .92rem; }
.brand { display:flex; align-items:center; gap:.65rem; margin-bottom:.2rem; }
.brand-name { font-family: Georgia, serif; font-weight:700; color:#1F3A5F; font-size:1.12rem; line-height:1.1; }
.brand-tag { color:#8A7B63; font-size:.72rem; letter-spacing:.02em; }
.kpi-card { background:#fff; border:1px solid #EFE7D8; border-radius:14px; padding:.9rem 1rem .8rem 1rem; box-shadow:0 2px 8px rgba(31,58,95,.05); border-left:5px solid #C9CFD8; min-height:104px; margin-bottom:.55rem; }
.kpi-card .k { font-size:.72rem; text-transform:uppercase; letter-spacing:.06em; color:#7A8591; font-weight:600; }
.kpi-card .v { font-size:1.55rem; font-weight:700; color:#1F3A5F; margin:.18rem 0 .05rem 0; line-height:1.15; }
.kpi-card .s { font-size:.73rem; color:#8A8F98; }
.tone-good { border-left-color:#2A9D8F; }
.tone-warn { border-left-color:#E9C46A; }
.tone-bad { border-left-color:#C1121F; }
.tone-info { border-left-color:#1F3A5F; }
.tone-accent { border-left-color:#E09F3E; }
.section-title { font-family: Georgia, serif; color:#1F3A5F; font-size:1.15rem; font-weight:700; margin:1.1rem 0 .55rem 0; }
.insight { border-radius:12px; padding:.75rem .9rem; margin-bottom:.55rem; border:1px solid transparent; }
.insight .t { font-weight:700; font-size:.86rem; color:#1D1D1B; }
.insight .b { font-size:.8rem; color:#3F4752; margin-top:.15rem; }
.insight .a { font-size:.76rem; color:#5E6772; margin-top:.25rem; font-style:italic; }
.insight.danger { background:#FDF0F0; border-color:#F4C7C7; }
.insight.warning { background:#FFF8E4; border-color:#F1DFA6; }
.insight.success { background:#EFF8F5; border-color:#BEE3D9; }
.insight.info { background:#EFF3F9; border-color:#CBD8E8; }
.note { background:#FBF6EC; border:1px dashed #E4D6BC; border-radius:10px; padding:.55rem .8rem; font-size:.8rem; color:#5F5748; }
.stTabs [data-baseweb="tab-list"] { gap: .5rem; }
.stTabs [data-baseweb="tab"] { background:#FBF6EC; border-radius:8px; padding:.3rem .8rem; }
[data-testid="stMetricValue"] { color:#1F3A5F; }
h3 { color:#1F3A5F; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

PAGES = ["Overview", "Orders", "Tables", "Kitchen", "Inventory", "Sales", "Profit & Customer"]
MONTHS = {10: "Okt", 11: "Nov", 12: "Des", 1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun", 7: "Jul", 8: "Agu", 9: "Sep"}
PLOT_CFG = {"displayModeBar": False, "responsive": True}


def rp(v: float) -> str:
    return f"Rp {v:,.0f}".replace(",", ".")


def num(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


def dec(v: float, digits: int = 1) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


def pct(v: float, digits: int = 1) -> str:
    return f"{v:.{digits}f}%".replace(".", ",")


def fmt_date(value) -> str:
    return f"{value.day} {MONTHS[value.month]} {value.year}"


@st.cache_data(show_spinner=False)
def get_data() -> dict[str, pd.DataFrame]:
    return load.load_clean()


@st.cache_data(show_spinner=False)
def wordcloud_png(freq: tuple[tuple[str, int], ...]) -> bytes:
    from wordcloud import WordCloud

    frequencies = dict(freq)
    palette = ["#1F3A5F", "#E09F3E", "#9E2A2B", "#2A9D8F", "#7B6D8D"]

    def color_func(*args, **kwargs):
        word = kwargs.get("word", "")
        return palette[sum(map(ord, word)) % len(palette)]

    cloud = WordCloud(width=1100, height=480, background_color="#FFF6E9", max_words=90, prefer_horizontal=0.95, color_func=color_func)
    cloud.generate_from_frequencies(frequencies)
    buffer = BytesIO()
    cloud.to_image().save(buffer, format="PNG")
    return buffer.getvalue()


def chart(fig) -> None:
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CFG)


def page_header(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="page-head"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def kpi_grid(items: list[tuple[str, str, str, str]], per_row: int = 4) -> None:
    for start in range(0, len(items), per_row):
        cols = st.columns(per_row)
        for col, (label, value, sub, tone) in zip(cols, items[start : start + per_row]):
            col.markdown(
                f'<div class="kpi-card tone-{tone}"><div class="k">{label}</div>'
                f'<div class="v">{value}</div><div class="s">{sub}</div></div>',
                unsafe_allow_html=True,
            )


def render_insights(insights: list[dict[str, str]]) -> None:
    section("Insight otomatis")
    cols = st.columns(2)
    for i, ins in enumerate(insights):
        with cols[i % 2]:
            st.markdown(
                f'<div class="insight {ins["level"]}"><div class="t">{ins["judul"]}</div>'
                f'<div class="b">{ins["isi"]}</div><div class="a">Saran: {ins["saran"]}</div></div>',
                unsafe_allow_html=True,
            )


def branch_labels(data: dict[str, pd.DataFrame]) -> dict[str, str]:
    return {r.branch_id: r.branch_name.split(" - ")[-1] for r in data["branches"].itertuples()}


def date_bounds(data: dict[str, pd.DataFrame]):
    return data["orders"]["order_date_ts"].min().date(), data["orders"]["order_date_ts"].max().date()


def sidebar_filters(data: dict[str, pd.DataFrame]):
    st.sidebar.markdown(
        '<div class="brand"><div><div class="brand-name">Angkringan Senja</div>'
        '<div class="brand-tag">Hangatnya senja, nikmatnya angkringan</div></div></div>',
        unsafe_allow_html=True,
    )
    st.sidebar.caption("Dashboard analitik operasional · 3 cabang di Padang")
    st.sidebar.divider()
    page = st.sidebar.radio("Navigasi", PAGES, key="nav")
    st.sidebar.divider()
    st.sidebar.markdown("**Filter data**")
    dmin, dmax = date_bounds(data)
    date_range = st.sidebar.date_input(
        "Rentang tanggal",
        value=(dmin, dmax),
        min_value=dmin,
        max_value=dmax,
        key="f_date",
        format="DD/MM/YYYY",
    )
    if isinstance(date_range, (tuple, list)):
        start = date_range[0] if date_range else dmin
        end = date_range[-1] if len(date_range) > 1 else start
    else:
        start = end = date_range
    labels = branch_labels(data)
    branch_ids = list(labels)
    branches = st.sidebar.multiselect("Cabang", branch_ids, default=branch_ids, format_func=lambda b: labels[b], key="f_branch")
    channels = st.sidebar.multiselect("Kanal pesanan", ["Dine-in", "Takeaway", "Delivery"], default=["Dine-in", "Takeaway", "Delivery"], key="f_channel")
    categories = st.sidebar.multiselect(
        "Kategori menu",
        sorted(data["menu"]["category"].unique()),
        default=sorted(data["menu"]["category"].unique()),
        key="f_cat",
        help="Filter kategori hanya memengaruhi grafik dan tabel menu pada halaman Sales dan Profit & Customer.",
    )
    if st.sidebar.button("Atur ulang filter", use_container_width=True):
        for key in ("f_date", "f_branch", "f_channel", "f_cat"):
            st.session_state.pop(key, None)
        st.rerun()
    st.sidebar.caption("Sumber: dataset sintetis 1–30 Oktober 2026 · 1.000 pesanan · 22 menu")
    return page, start, end, branches, channels, categories


def latest_orders_table(data: dict[str, pd.DataFrame], rows: int = 20) -> None:
    orders = data["orders"].sort_values("order_datetime", ascending=False).head(rows).copy()
    labels = branch_labels(data)
    show = pd.DataFrame(
        {
            "Pesanan": orders["order_id"],
            "Waktu": orders["order_datetime"].dt.strftime("%d/%m %H:%M"),
            "Cabang": orders["branch_id"].map(labels),
            "Kanal": orders["channel"],
            "Meja": orders["table_id"].replace("-", "—"),
            "Status": orders["order_status"],
            "Persiapan (mnt)": orders["preparation_time_min"],
            "Total": orders["total_amount"],
        }
    )
    st.dataframe(
        show,
        hide_index=True,
        use_container_width=True,
        column_config={"Total": st.column_config.NumberColumn(format="Rp %d")},
    )


def page_overview(data: dict[str, pd.DataFrame], subtitle: str) -> None:
    k = M.compute_kpis(data)
    page_header("Overview", subtitle)
    kpi_grid(
        [
            ("Revenue", rp(k["revenue"]), f"{k['n_days']} hari · {len(data['branches'])} cabang", "info"),
            ("Pesanan selesai", num(k["orders"]), f"{k['cancelled']} dibatalkan ({pct(k['cancel_pct'])})", "info"),
            ("Nilai pesanan rata-rata", rp(k["aov"]), "per pesanan selesai", "accent"),
            ("Margin kotor", pct(k["margin_pct"]), f"laba {rp(k['gross_profit'])}", "good" if k["margin_pct"] >= M.TARGET["margin"] else "warn"),
            ("Rata-rata persiapan", f"{dec(k['avg_prep'])} mnt", f"median {dec(k['median_prep'], 0)} mnt · target ≤{M.TARGET['prep']:.0f}", "warn" if k["avg_prep"] > M.TARGET["prep"] else "good"),
            ("Tepat waktu", pct(k["ontime_pct"]), f"{k['late']} pesanan > 20 menit", "warn" if k["ontime_pct"] < M.TARGET["ontime"] else "good"),
            ("Okupansi meja", pct(k["occupancy_pct"]), f"{k['table_days']} dari {k['active_tables'] * k['n_days']} meja-hari", "warn" if k["occupancy_pct"] < M.TARGET["occupancy"] else "good"),
            ("Rating pelanggan", f"{dec(k['rating'], 2)}/5", f"{k['n_feedback']} ulasan", "good" if k["rating"] >= M.TARGET["rating"] else "warn"),
        ]
    )
    render_insights(M.build_insights(data))
    daily = M.daily_summary(data)
    chart(charts.fig_revenue_daily(daily))
    col1, col2 = st.columns([1.15, 1])
    with col1:
        chart(charts.fig_branch_revenue(M.branch_summary(data)))
    with col2:
        chart(charts.fig_channel_donut(M.channel_summary(data)))
    col3, col4 = st.columns([1.2, 1])
    with col3:
        chart(charts.fig_heatmap(data))
    with col4:
        chart(charts.fig_category_donut(M.category_summary(data)))
    section("Sebaran cabang")
    chart(charts.fig_map(data["branches"], M.branch_summary(data)))


def page_orders(data: dict[str, pd.DataFrame], subtitle: str) -> None:
    k = M.compute_kpis(data)
    page_header("Orders", subtitle)
    kpi_grid(
        [
            ("Total pesanan", num(len(data["orders"])), f"{k['orders']} selesai", "info"),
            ("Dibatalkan", num(k["cancelled"]), pct(k["cancel_pct"]), "bad" if k["cancel_pct"] > 5 else "good"),
            ("Nilai pesanan rata-rata", rp(k["aov"]), "dari pesanan selesai", "accent"),
            ("Pesanan berdiskon", pct(k["discount_pct"]), f"total {rp(k['discount_total'])}", "warn" if k["discount_pct"] > 15 else "info"),
        ]
    )
    chart(charts.fig_hourly(M.hourly_summary(data)))
    col1, col2 = st.columns(2)
    with col1:
        chart(charts.fig_channel_donut(M.channel_summary(data)))
    with col2:
        chart(charts.fig_payment(M.payment_summary(data)))
    col3, col4 = st.columns(2)
    with col3:
        chart(charts.fig_discount(M.discount_summary(data)))
    with col4:
        chart(charts.fig_heatmap(data))
    section("Pesanan terbaru")
    latest_orders_table(data, 25)
    csv = data["orders"].sort_values("order_datetime", ascending=False).to_csv(index=False).encode("utf-8")
    st.download_button("Unduh data pesanan (CSV)", csv, file_name="angkringan_senja_orders.csv", mime="text/csv")
    st.markdown('<div class="note">Pesanan berstatus <b>Dibatalkan</b> tetap ditampilkan pada tabel, tetapi tidak dihitung dalam revenue, KPI dapur, dan rating.</div>', unsafe_allow_html=True)


def page_tables(data: dict[str, pd.DataFrame], subtitle: str) -> None:
    k = M.compute_kpis(data)
    page_header("Tables", subtitle)
    tables = M.table_summary(data)
    kpi_grid(
        [
            ("Okupansi meja", pct(k["occupancy_pct"]), f"target ≥{M.TARGET['occupancy']:.0f}%", "warn" if k["occupancy_pct"] < M.TARGET["occupancy"] else "good"),
            ("Kursi terpakai", pct(k["seat_occupancy_pct"]), f"{num(k['customers'])} tamu dine-in", "info"),
            ("Meja aktif", num(k["active_tables"]), f"{num(sum(r.seat_capacity for r in data['tables'].itertuples()))} kursi", "accent"),
            ("Meja-hari terpakai", num(k["table_days"]), f"dari {num(k['active_tables'] * k['n_days'])} tersedia", "info"),
        ]
    )
    if k["dine_orders"] == 0:
        st.warning("Tidak ada pesanan dine-in pada kombinasi filter ini. Pilih kanal Dine-in untuk melihat okupansi.")
        return
    col1, col2 = st.columns([1, 1])
    with col1:
        chart(charts.fig_branch_occupancy(M.branch_summary(data)))
    with col2:
        chart(charts.fig_table_type(tables))
    chart(charts.fig_table_util(tables))
    section("Rincian meja")
    show = tables[["table_id", "branch_short", "table_type", "seat_capacity", "days_used", "util_pct", "orders", "guests", "revenue"]].copy()
    show.columns = ["Meja", "Cabang", "Tipe", "Kursi", "Hari terpakai", "Utilisasi %", "Pesanan", "Tamu", "Revenue"]
    st.dataframe(
        show,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Utilisasi %": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%"),
            "Revenue": st.column_config.NumberColumn(format="Rp %d"),
        },
    )
    st.markdown('<div class="note">Okupansi meja = meja-hari yang terpakai pesanan dine-in ÷ (jumlah meja aktif × jumlah hari pada filter). Okupansi kursi memakai jumlah tamu ÷ kapasitas kursi.</div>', unsafe_allow_html=True)


def page_kitchen(data: dict[str, pd.DataFrame], subtitle: str) -> None:
    k = M.compute_kpis(data)
    page_header("Kitchen", subtitle)
    kpi_grid(
        [
            ("Rata-rata persiapan", f"{dec(k['avg_prep'])} mnt", f"target ≤{M.TARGET['prep']:.0f} menit", "warn" if k["avg_prep"] > M.TARGET["prep"] else "good"),
            ("Median persiapan", f"{dec(k['median_prep'], 0)} mnt", "setengah pesanan lebih cepat", "info"),
            ("Tepat waktu", pct(k["ontime_pct"]), f"target ≥{M.TARGET['ontime']:.0f}%", "warn" if k["ontime_pct"] < M.TARGET["ontime"] else "good"),
            ("Pesanan terlambat", num(k["late"]), pct(k["late_pct"]), "bad" if k["late_pct"] > 10 else "warn"),
        ]
    )
    chart(charts.fig_prep_hist(data))
    col1, col2 = st.columns(2)
    with col1:
        chart(charts.fig_prep_box(data, "branch_id"))
    with col2:
        chart(charts.fig_prep_box(data, "channel"))
    col3, col4 = st.columns(2)
    with col3:
        chart(charts.fig_late_hours(M.hourly_summary(data)))
    with col4:
        chart(charts.fig_hourly(M.hourly_summary(data)))
    section("Pesanan terlambat")
    done = M.completed(data["orders"])
    late = done[done["preparation_time_min"] > 20].sort_values("preparation_time_min", ascending=False).head(30).copy()
    labels = branch_labels(data)
    late_show = pd.DataFrame(
        {
            "Pesanan": late["order_id"],
            "Waktu": late["order_datetime"].dt.strftime("%d/%m %H:%M"),
            "Cabang": late["branch_id"].map(labels),
            "Kanal": late["channel"],
            "Persiapan (mnt)": late["preparation_time_min"],
            "Total": late["total_amount"],
        }
    )
    st.dataframe(late_show, hide_index=True, use_container_width=True, column_config={"Total": st.column_config.NumberColumn(format="Rp %d")})
    st.markdown('<div class="note">Ambang terlambat mengikuti catatan dataset: persiapan lebih dari 20 menit. Karena data tidak memuat stasiun dapur, analisis difokuskan pada cabang, kanal, dan jam.</div>', unsafe_allow_html=True)


def page_inventory(data: dict[str, pd.DataFrame], subtitle: str) -> None:
    k = M.compute_kpis(data)
    page_header("Inventory", subtitle)
    inv = M.inventory_summary(data)
    kpi_grid(
        [
            ("Nilai inventaris", rp(k["inv_value"]), "snapshot 30 Okt 2026", "info"),
            ("Nilai berisiko", rp(k["inv_alert_value"]), f"{pct(k['inv_alert_pct'])} dari total", "warn" if k["inv_alert_pct"] > 4 else "good"),
            ("Bahan kritis", num(k["critical_count"]), "stok ≤ batas minimum", "bad" if k["critical_count"] else "good"),
            ("Bahan menipis", num(k["low_count"]), "perlu restock 2–3 hari", "warn" if k["low_count"] else "good"),
        ]
    )
    col1, col2 = st.columns([1, 1])
    with col1:
        chart(charts.fig_inventory_status(inv))
    with col2:
        chart(charts.fig_inventory_value(inv))
    section("Bahan yang perlu ditindaklanjuti")
    alert = inv[inv["stock_status"] != "Aman"].copy()
    show = pd.DataFrame(
        {
            "Cabang": alert["branch_short"],
            "Bahan": alert["ingredient_name"],
            "Stok": alert["current_stock"].map(lambda v: dec(v, 2)),
            "Satuan": alert["unit"],
            "Minimum": alert["minimum_stock"].map(lambda v: dec(v, 0)),
            "Status": alert["stock_status"],
            "Rasio stok/min": alert["ratio"].map(lambda v: dec(v, 2)),
            "Saran restock": alert["restock_qty"].map(lambda v: dec(v, 2)),
            "Estimasi biaya": alert["restock_cost"],
        }
    )
    st.dataframe(
        show,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Status": st.column_config.TextColumn(),
            "Estimasi biaya": st.column_config.NumberColumn(format="Rp %d"),
        },
    )
    section("Seluruh bahan")
    full = pd.DataFrame(
        {
            "Cabang": inv["branch_short"],
            "Bahan": inv["ingredient_name"],
            "Stok": inv["current_stock"],
            "Satuan": inv["unit"],
            "Minimum": inv["minimum_stock"],
            "Status": inv["stock_status"],
            "Harga satuan": inv["unit_cost"],
            "Nilai stok": inv["value"],
        }
    )
    st.dataframe(
        full,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Harga satuan": st.column_config.NumberColumn(format="Rp %d"),
            "Nilai stok": st.column_config.NumberColumn(format="Rp %d"),
        },
    )
    st.download_button("Unduh data inventaris (CSV)", inv.to_csv(index=False).encode("utf-8"), file_name="angkringan_senja_inventory.csv", mime="text/csv")
    st.markdown('<div class="note">Saran restock = 1,5 × stok minimum − stok saat ini (minimum 0). Dataset tidak memuat tanggal kadaluarsa, sehingga analisis food waste tidak dihitung; sebagai gantinya dipakai nilai stok berisiko.</div>', unsafe_allow_html=True)


def page_sales(data: dict[str, pd.DataFrame], subtitle: str, categories: list[str]) -> None:
    k = M.compute_kpis(data)
    page_header("Sales", subtitle)
    menus = M.menu_summary(data)
    if categories:
        menus = menus[menus["category"].isin(categories)]
    cats = M.category_summary(data)
    if categories:
        cats = cats[cats["category"].isin(categories)]
    kpi_grid(
        [
            ("Revenue", rp(k["revenue"]), f"{k['orders']} pesanan selesai", "info"),
            ("Nilai pesanan rata-rata", rp(k["aov"]), "average order value", "accent"),
            ("Menu terjual", num(menus["qty"].sum()), f"{num(menus['orders'].sum())} baris menu", "info"),
            ("Diskon", rp(k["discount_total"]), f"{k['discount_orders']} pesanan ({pct(k['discount_pct'])})", "warn"),
        ]
    )
    chart(charts.fig_revenue_daily(M.daily_summary(data)))
    col1, col2 = st.columns(2)
    with col1:
        chart(charts.fig_menu_qty(menus))
    with col2:
        chart(charts.fig_menu_revenue(menus))
    col3, col4 = st.columns([1, 1])
    with col3:
        chart(charts.fig_category_donut(cats))
    with col4:
        chart(charts.fig_branch_revenue(M.branch_summary(data)))
    section("Rincian menu")
    show = menus[["menu_name", "category", "selling_price", "qty", "orders", "revenue", "food_cost_total", "profit", "margin_pct", "penetration_pct"]].copy()
    show.columns = ["Menu", "Kategori", "Harga", "Porsi", "Pesanan", "Revenue", "Food cost", "Laba kotor", "Margin %", "Penetrasi %"]
    st.dataframe(
        show,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Harga": st.column_config.NumberColumn(format="Rp %d"),
            "Revenue": st.column_config.NumberColumn(format="Rp %d"),
            "Food cost": st.column_config.NumberColumn(format="Rp %d"),
            "Laba kotor": st.column_config.NumberColumn(format="Rp %d"),
            "Margin %": st.column_config.NumberColumn(format="%.1f%%"),
            "Penetrasi %": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )
    if not categories:
        st.info("Tidak ada kategori yang dipilih; grafik menu menampilkan seluruh kategori.")
    section("Kinerja pegawai")
    staff = M.staff_summary(data)
    show_staff = staff[["staff_name", "role", "branch_short", "orders", "revenue", "aov", "prep"]].copy()
    show_staff.columns = ["Pegawai", "Peran", "Cabang", "Pesanan", "Revenue", "Rata-rata/pesanan", "Persiapan (mnt)"]
    st.dataframe(
        show_staff,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Revenue": st.column_config.NumberColumn(format="Rp %d"),
            "Rata-rata/pesanan": st.column_config.NumberColumn(format="Rp %d"),
            "Persiapan (mnt)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    st.markdown('<div class="note">Penetrasi = jumlah pesanan yang memuat menu tersebut ÷ jumlah pesanan selesai. Filter kategori di sidebar hanya memengaruhi grafik dan tabel menu pada halaman ini serta halaman Profit & Customer.</div>', unsafe_allow_html=True)


def page_profit(data: dict[str, pd.DataFrame], subtitle: str, categories: list[str]) -> None:
    k = M.compute_kpis(data)
    page_header("Profit & Customer", subtitle)
    menus = M.menu_summary(data)
    if categories:
        menus = menus[menus["category"].isin(categories)]
    fb = M.feedback_summary(data)
    words = M.word_frequencies(data, 20)
    kpi_grid(
        [
            ("Laba kotor", rp(k["gross_profit"]), f"revenue {rp(k['revenue'])}", "good" if k["margin_pct"] >= M.TARGET["margin"] else "warn"),
            ("Margin kotor", pct(k["margin_pct"]), f"target ≥{M.TARGET['margin']:.0f}%", "good" if k["margin_pct"] >= M.TARGET["margin"] else "warn"),
            ("Food cost", rp(k["food_cost"]), pct(100 - k["margin_pct"]) + " dari revenue", "info"),
            ("Rating", f"{dec(k['rating'], 2)}/5", f"{k['n_feedback']} ulasan · {pct(k['positive_share'])} rating 4–5", "good" if k["rating"] >= M.TARGET["rating"] else "warn"),
        ]
    )
    chart(charts.fig_price_margin(menus))
    col1, col2 = st.columns(2)
    with col1:
        chart(charts.fig_menu_margin(menus))
    with col2:
        chart(charts.fig_rating_dist(fb["distribution"]))
    col3, col4 = st.columns(2)
    with col3:
        chart(charts.fig_rating_branch(fb))
    with col4:
        if not words.empty:
            chart(charts.fig_words(words))
    if not words.empty:
        section("Word cloud ulasan")
        freq = tuple(zip(words["word"], words["count"]))
        st.image(wordcloud_png(freq), use_container_width=True)
    else:
        st.info("Belum ada ulasan pada kombinasi filter ini.")
    section("Ulasan terbaru")
    reviews = fb["reviews"].head(15).copy()
    show = pd.DataFrame(
        {
            "Tanggal": pd.to_datetime(reviews["feedback_datetime"]).dt.strftime("%d/%m %H:%M"),
            "Rating": reviews["rating"],
            "Ulasan": reviews["review_text"],
        }
    )
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.markdown('<div class="note">Korelasi rating dengan waktu persiapan hanya {:.2f}; artinya kepuasan pelanggan pada dataset ini lebih dipengaruhi faktor lain (rasa, harga, suasana) daripada kecepatan sajian. Ulasan 2–3 bintang tetap perlu ditindaklanjuti.</div>'.format(fb["corr_prep"]), unsafe_allow_html=True)


def main() -> None:
    data = get_data()
    page, start, end, branches, channels, categories = sidebar_filters(data)
    filtered = M.filter_data(data, start=start, end=end, branches=branches, channels=channels)
    if filtered["orders"].empty:
        st.warning("Tidak ada pesanan pada kombinasi filter ini. Ubah rentang tanggal, cabang, atau kanal.")
        st.stop()
    n_branch = len(filtered["branches"])
    n_chan = len(channels) if channels else 3
    subtitle = f"Periode {fmt_date(start)} – {fmt_date(end)} · {n_branch} cabang · {n_chan} kanal · data bersih 1.000 pesanan"
    if page == "Overview":
        page_overview(filtered, subtitle)
    elif page == "Orders":
        page_orders(filtered, subtitle)
    elif page == "Tables":
        page_tables(filtered, subtitle)
    elif page == "Kitchen":
        page_kitchen(filtered, subtitle)
    elif page == "Inventory":
        page_inventory(filtered, subtitle)
    elif page == "Sales":
        page_sales(filtered, subtitle, categories)
    else:
        page_profit(filtered, subtitle, categories)
    st.divider()
    st.caption("Angkringan Senja · Proyek Akhir Visualisasi Data · dataset sintetis (seed 42) · dibuat dengan Streamlit, Plotly, dan pandas.")


main()