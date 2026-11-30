"""Grafik Plotly dengan identitas visual Angkringan Senja."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import metrics as M

BRAND = {
    "primary": "#1F3A5F",
    "secondary": "#E09F3E",
    "accent": "#9E2A2B",
    "success": "#2A9D8F",
    "warning": "#E9C46A",
    "danger": "#C1121F",
    "neutral": "#FFF6E9",
    "ink": "#1D1D1B",
    "muted": "#6C757D",
    "line": "#E9ECF1",
}
COLORWAY = [BRAND["primary"], BRAND["secondary"], BRAND["accent"], BRAND["success"], "#7B6D8D", "#457B9D"]
CHANNEL_COLORS = {"Dine-in": BRAND["primary"], "Takeaway": BRAND["secondary"], "Delivery": BRAND["accent"]}
STATUS_COLORS = {"Aman": BRAND["success"], "Menipis": BRAND["warning"], "Kritis": BRAND["danger"]}
DAY_LABELS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _layout(fig: go.Figure, height: int = 360, title: str | None = None, legend: bool = True) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        colorway=COLORWAY,
        font=dict(family="Inter, Segoe UI, Helvetica, sans-serif", size=12, color=BRAND["ink"]),
        title=dict(text=title, font=dict(size=15, color=BRAND["primary"]), x=0, xanchor="left") if title else None,
        margin=dict(l=10, r=18, t=52 if title else 18, b=10),
        height=height,
        hoverlabel=dict(bgcolor="white", bordercolor=BRAND["line"], font=dict(color=BRAND["ink"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=-0.28, x=0, title=None) if legend else dict(),
    )
    fig.update_xaxes(showgrid=False, tickfont=dict(color=BRAND["muted"]), title_font=dict(color=BRAND["muted"]))
    fig.update_yaxes(gridcolor=BRAND["line"], zeroline=False, tickfont=dict(color=BRAND["muted"]), title_font=dict(color=BRAND["muted"]))
    return fig


def fig_revenue_daily(daily: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["order_date_ts"],
            y=daily["revenue"],
            mode="lines+markers",
            name="Revenue harian",
            line=dict(color=BRAND["primary"], width=2.4),
            marker=dict(size=6, color=BRAND["primary"], line=dict(width=1.5, color="white")),
            fill="tozeroy",
            fillcolor="rgba(31,58,95,0.07)",
            hovertemplate="%{x|%d %b %Y}<br>Revenue: Rp %{y:,.0f}<extra></extra>",
        )
    )
    ma = daily["revenue"].rolling(7, min_periods=1).mean()
    fig.add_trace(
        go.Scatter(
            x=daily["order_date_ts"],
            y=ma,
            mode="lines",
            name="Rata-rata 7 hari",
            line=dict(color=BRAND["secondary"], width=2, dash="dash"),
            hovertemplate="Rata-rata 7 hari: Rp %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="Rp ", tickformat=",.0f")
    return _layout(fig, 380, "Tren revenue harian")


def fig_hourly(hourly: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=hourly["hour"],
            y=hourly["orders"],
            name="Jumlah pesanan",
            marker_color=BRAND["secondary"],
            marker_line_width=0,
            hovertemplate="Pukul %{x}.00<br>Pesanan: %{y}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=hourly["hour"],
            y=hourly["prep"],
            name="Rata-rata persiapan (menit)",
            mode="lines+markers",
            line=dict(color=BRAND["primary"], width=2.2),
            marker=dict(size=6),
            hovertemplate="Pukul %{x}.00<br>Persiapan: %{y:.1f} menit<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(y=20, line=dict(color=BRAND["danger"], width=1.4, dash="dot"), annotation_text="Batas terlambat 20 menit", annotation_position="top left", secondary_y=True)
    fig.update_xaxes(tickmode="linear", tick0=16, dtick=1, ticksuffix=":00")
    fig.update_yaxes(title_text="Pesanan", secondary_y=False)
    fig.update_yaxes(title_text="Menit", secondary_y=True, showgrid=False)
    return _layout(fig, 380, "Pesanan dan waktu persiapan per jam")


def fig_branch_revenue(branch: pd.DataFrame) -> go.Figure:
    df = branch.sort_values("revenue")
    fig = go.Figure(
        go.Bar(
            x=df["revenue"],
            y=df["short_name"],
            orientation="h",
            marker_color=[BRAND["primary"], BRAND["secondary"], BRAND["accent"]][: len(df)][::-1],
            text=[f"Rp {v:,.0f}".replace(",", ".") for v in df["revenue"]],
            textposition="outside",
            cliponaxis=False,
            customdata=df[["share_pct", "orders"]].values,
            hovertemplate="%{y}<br>Revenue: %{text}<br>Pangsa: %{customdata[0]:.1f}%<br>Pesanan: %{customdata[1]}<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, df["revenue"].max() * 1.28])
    return _layout(fig, 330, "Revenue per cabang")


def fig_channel_donut(channel: pd.DataFrame) -> go.Figure:
    fig = px.pie(
        channel,
        values="revenue",
        names="channel",
        hole=0.58,
        color="channel",
        color_discrete_map=CHANNEL_COLORS,
    )
    fig.update_traces(
        textinfo="label+percent",
        textposition="outside",
        hovertemplate="%{label}<br>Rp %{value:,.0f}<br>%{percent}<extra></extra>",
        marker=dict(line=dict(color="white", width=2)),
    )
    fig.add_annotation(text=f"<b>{len(channel)}</b><br>kanal", showarrow=False, font=dict(size=15, color=BRAND["muted"]))
    return _layout(fig, 330, "Komposisi revenue per kanal")


def fig_payment(pay: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=pay["payment_method"],
            y=pay["revenue"],
            marker_color=[BRAND["primary"], BRAND["secondary"], BRAND["accent"]],
            text=[f"{v:.1f}%" for v in pay["share_pct"]],
            textposition="outside",
            hovertemplate="%{x}<br>Rp %{y:,.0f}<br>Pangsa: %{text}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="Rp ", tickformat=",.0f")
    return _layout(fig, 320, "Metode pembayaran", legend=False)


def fig_menu_qty(menus: pd.DataFrame, n: int = 10) -> go.Figure:
    df = menus.nlargest(n, "qty").sort_values("qty")
    fig = go.Figure(
        go.Bar(
            x=df["qty"],
            y=df["menu_name"],
            orientation="h",
            marker_color=BRAND["secondary"],
            text=df["qty"].astype(int),
            textposition="outside",
            cliponaxis=False,
            customdata=df[["category", "revenue"]].values,
            hovertemplate="%{y}<br>%{x} porsi<br>%{customdata[0]}<br>Rp %{customdata[1]:,.0f}<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, df["qty"].max() * 1.2])
    return _layout(fig, 430, f"{n} menu terlaris (porsi)", legend=False)


def fig_menu_revenue(menus: pd.DataFrame, n: int = 10) -> go.Figure:
    df = menus.nlargest(n, "revenue").sort_values("revenue")
    fig = go.Figure(
        go.Bar(
            x=df["revenue"],
            y=df["menu_name"],
            orientation="h",
            marker_color=BRAND["primary"],
            text=[f"Rp {v:,.0f}".replace(",", ".") for v in df["revenue"]],
            textposition="outside",
            cliponaxis=False,
            customdata=df[["margin_pct", "qty"]].values,
            hovertemplate="%{y}<br>%{text}<br>Margin: %{customdata[0]:.1f}%<br>%{customdata[1]} porsi<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, df["revenue"].max() * 1.32])
    return _layout(fig, 430, f"{n} menu dengan revenue tertinggi", legend=False)


def fig_category_donut(cat: pd.DataFrame) -> go.Figure:
    fig = px.pie(cat, values="revenue", names="category", hole=0.55)
    fig.update_traces(
        textinfo="label+percent",
        textposition="inside",
        marker=dict(line=dict(color="white", width=2)),
        hovertemplate="%{label}<br>Rp %{value:,.0f}<br>%{percent}<extra></extra>",
    )
    return _layout(fig, 380, "Pangsa revenue per kategori")


def fig_prep_hist(data: dict) -> go.Figure:
    done = M.completed(data["orders"])
    fig = go.Figure(
        go.Histogram(
            x=done["preparation_time_min"],
            nbinsx=20,
            marker_color=BRAND["secondary"],
            marker_line=dict(color="white", width=1),
            hovertemplate="Persiapan %{x} menit<br>%{y} pesanan<extra></extra>",
        )
    )
    fig.add_vline(x=20, line=dict(color=BRAND["danger"], width=1.6, dash="dash"), annotation_text="Batas 20 menit", annotation_position="top right")
    fig.add_vline(x=float(done["preparation_time_min"].mean()), line=dict(color=BRAND["primary"], width=1.6, dash="dot"), annotation_text=f"Rata-rata {done['preparation_time_min'].mean():.1f} menit", annotation_position="top left")
    fig.update_xaxes(title_text="Menit")
    fig.update_yaxes(title_text="Jumlah pesanan")
    return _layout(fig, 350, "Distribusi waktu persiapan", legend=False)


def fig_prep_box(data: dict, by: str = "channel") -> go.Figure:
    done = M.completed(data["orders"])
    if by == "branch_id":
        names = data["branches"].set_index("branch_id")["branch_name"].str.split(" - ").str[-1]
        done = done.assign(group=done["branch_id"].map(names))
        title = "Waktu persiapan per cabang"
        order = list(names.values)
    else:
        done = done.assign(group=done["channel"])
        title = "Waktu persiapan per kanal"
        order = ["Dine-in", "Takeaway", "Delivery"]
    fig = px.box(done, x="group", y="preparation_time_min", color="group", color_discrete_sequence=COLORWAY, category_orders={"group": order})
    fig.update_traces(hovertemplate="%{x}<br>%{y} menit<extra></extra>", marker=dict(size=4))
    fig.add_hline(y=20, line=dict(color=BRAND["danger"], width=1.3, dash="dot"))
    fig.update_xaxes(title_text="")
    fig.update_yaxes(title_text="Menit")
    return _layout(fig, 350, title, legend=False)


def fig_price_margin(menus: pd.DataFrame) -> go.Figure:
    df = menus.copy()
    fig = px.scatter(
        df,
        x="selling_price",
        y="margin_pct",
        size="qty",
        color="category",
        hover_name="menu_name",
        text="menu_name",
        size_max=38,
        color_discrete_sequence=COLORWAY,
    )
    fig.update_traces(textposition="top center", textfont=dict(size=9, color=BRAND["muted"]), hovertemplate="%{hovertext}<br>Harga: Rp %{x:,.0f}<br>Margin: %{y:.1f}%<extra></extra>")
    fig.add_hline(y=M.TARGET["menu_margin"], line=dict(color=BRAND["danger"], width=1.5, dash="dash"), annotation_text=f"Target margin {M.TARGET['menu_margin']:.0f}%", annotation_position="bottom right")
    fig.update_xaxes(tickprefix="Rp ", tickformat=",.0f", title_text="Harga jual")
    fig.update_yaxes(ticksuffix="%", title_text="Margin kotor")
    return _layout(fig, 430, "Harga jual vs margin menu")


def fig_rating_dist(dist: pd.DataFrame) -> go.Figure:
    colors = [BRAND["danger"], BRAND["danger"], BRAND["warning"], BRAND["success"], BRAND["primary"]]
    fig = go.Figure(
        go.Bar(
            x=[f"{int(r)} bintang" for r in dist["rating"]],
            y=dist["count"],
            marker_color=colors,
            text=dist["count"],
            textposition="outside",
            customdata=dist["share_pct"],
            hovertemplate="%{x}<br>%{y} ulasan (%{customdata:.1f}%)<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="Jumlah ulasan")
    return _layout(fig, 330, "Distribusi rating pelanggan", legend=False)


def fig_rating_branch(fb: dict) -> go.Figure:
    df = fb["by_branch"].copy().sort_values("rating")
    names = {"BR001": "Limau Manis", "BR002": "Khatib Sulaiman", "BR003": "Andalas"}
    df["name"] = df["branch_id"].map(names)
    fig = go.Figure(
        go.Bar(
            x=df["rating"],
            y=df["name"],
            orientation="h",
            marker_color=BRAND["success"],
            text=[f"{v:.2f}" for v in df["rating"]],
            textposition="outside",
            cliponaxis=False,
            customdata=df["n"],
            hovertemplate="%{y}<br>Rating %{x:.2f}/5<br>%{customdata} ulasan<extra></extra>",
        )
    )
    fig.update_xaxes(range=[3.5, 5], ticksuffix="")
    return _layout(fig, 300, "Rating rata-rata per cabang", legend=False)


def fig_inventory_status(inv: pd.DataFrame) -> go.Figure:
    pivot = inv.pivot_table(index="branch_short", columns="stock_status", values="inventory_id", aggfunc="count", fill_value=0)
    order = ["Aman", "Menipis", "Kritis"]
    pivot = pivot.reindex(columns=[c for c in order if c in pivot.columns], fill_value=0)
    fig = go.Figure()
    for status in pivot.columns:
        fig.add_trace(
            go.Bar(
                y=pivot.index,
                x=pivot[status],
                name=status,
                orientation="h",
                marker_color=STATUS_COLORS.get(status, BRAND["muted"]),
                hovertemplate=f"{status}: %{{x}} bahan<extra></extra>",
            )
        )
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Jumlah bahan")
    return _layout(fig, 320, "Status stok per cabang")


def fig_inventory_value(inv: pd.DataFrame, n: int = 10) -> go.Figure:
    df = inv.nlargest(n, "value").sort_values("value")
    fig = go.Figure(
        go.Bar(
            x=df["value"],
            y=df["ingredient_name"] + " · " + df["branch_short"],
            orientation="h",
            marker_color=BRAND["primary"],
            text=[f"Rp {v:,.0f}".replace(",", ".") for v in df["value"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Nilai stok %{text}<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, df["value"].max() * 1.3])
    return _layout(fig, 400, f"{n} bahan dengan nilai stok terbesar", legend=False)


def fig_table_util(tables: pd.DataFrame) -> go.Figure:
    df = tables.sort_values("util_pct")
    fig = go.Figure(
        go.Bar(
            x=df["util_pct"],
            y=df["table_id"],
            orientation="h",
            marker_color=[BRAND["primary"] if b == "BR002" else BRAND["secondary"] if b == "BR001" else BRAND["accent"] for b in df["branch_id"]],
            text=[f"{v:.0f}%" for v in df["util_pct"]],
            textposition="outside",
            cliponaxis=False,
            customdata=df[["branch_short", "days_used", "seat_capacity"]].values,
            hovertemplate="%{y}<br>%{customdata[0]} · %{customdata[2]} kursi<br>Terpakai %{customdata[1]} hari (%{x:.1f}%)<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, 100])
    fig.update_yaxes(tickfont=dict(size=10))
    return _layout(fig, 620, "Pemakaian tiap meja (% hari)", legend=False)


def fig_staff(staff: pd.DataFrame) -> go.Figure:
    df = staff.sort_values("revenue")
    fig = go.Figure(
        go.Bar(
            x=df["revenue"],
            y=df["staff_name"] + " · " + df["role"],
            orientation="h",
            marker_color=BRAND["primary"],
            text=[f"Rp {v:,.0f}".replace(",", ".") for v in df["revenue"]],
            textposition="outside",
            cliponaxis=False,
            customdata=df[["branch_short", "orders"]].values,
            hovertemplate="%{y}<br>%{customdata[0]} · %{customdata[1]} pesanan<br>Revenue %{text}<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, df["revenue"].max() * 1.35])
    fig.update_yaxes(tickfont=dict(size=10))
    return _layout(fig, 430, "Revenue yang dilayani per pegawai", legend=False)


def fig_map(branches: pd.DataFrame, branch: pd.DataFrame) -> go.Figure:
    df = branches.merge(branch[["branch_id", "revenue", "orders", "share_pct"]], on="branch_id")
    df["short_name"] = df["branch_name"].str.split(" - ").str[-1]
    fig = px.scatter_mapbox(
        df,
        lat="latitude",
        lon="longitude",
        size="revenue",
        color="short_name",
        hover_name="short_name",
        hover_data={"revenue": ":,.0f", "orders": True, "share_pct": ":.1f", "latitude": False, "longitude": False},
        color_discrete_sequence=COLORWAY,
        zoom=11.2,
        size_max=42,
    )
    fig.update_layout(mapbox_style="open-street-map")
    fig.update_traces(marker=dict(opacity=0.85))
    return _layout(fig, 430, "Sebaran cabang dan revenue di Padang")


def fig_discount(discount: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=discount["label"],
            y=discount["orders"],
            marker_color=[BRAND["muted"], BRAND["secondary"], BRAND["primary"]],
            text=discount["orders"],
            textposition="outside",
            customdata=discount["discount"],
            hovertemplate="%{x}<br>%{y} pesanan<br>Total diskon Rp %{customdata:,.0f}<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="Pesanan")
    return _layout(fig, 320, "Sebaran tingkat diskon", legend=False)


def fig_menu_margin(menus: pd.DataFrame, n: int = 10) -> go.Figure:
    df = menus.nsmallest(n, "margin_pct").sort_values("margin_pct")
    colors = [BRAND["danger"] if v < M.TARGET["menu_margin"] else BRAND["success"] for v in df["margin_pct"]]
    fig = go.Figure(
        go.Bar(
            x=df["margin_pct"],
            y=df["menu_name"],
            orientation="h",
            marker_color=colors,
            text=[f"{v:.1f}%" for v in df["margin_pct"]],
            textposition="outside",
            cliponaxis=False,
            customdata=df[["selling_price", "food_cost"]].values,
            hovertemplate="%{y}<br>Margin %{x:.1f}%<br>Harga Rp %{customdata[0]:,.0f} · Biaya Rp %{customdata[1]:,.0f}<extra></extra>",
        )
    )
    fig.add_vline(x=M.TARGET["menu_margin"], line=dict(color=BRAND["danger"], width=1.4, dash="dash"))
    fig.update_xaxes(range=[40, max(80, df["margin_pct"].max() + 6)], ticksuffix="%")
    return _layout(fig, 420, f"{n} menu dengan margin terendah", legend=False)


def fig_branch_occupancy(branch: pd.DataFrame) -> go.Figure:
    df = branch.sort_values("occupancy_pct")
    fig = go.Figure(
        go.Bar(
            x=df["short_name"],
            y=df["occupancy_pct"],
            marker_color=[BRAND["primary"], BRAND["secondary"], BRAND["accent"]],
            text=[f"{v:.1f}%" for v in df["occupancy_pct"]],
            textposition="outside",
            hovertemplate="%{x}<br>Okupansi %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_hline(y=M.TARGET["occupancy"], line=dict(color=BRAND["danger"], width=1.4, dash="dash"), annotation_text="Target 60%", annotation_position="top left")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return _layout(fig, 300, "Okupansi meja per cabang", legend=False)


def fig_late_hours(hourly: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=hourly["hour"],
            y=hourly["late"],
            marker_color=BRAND["danger"],
            text=hourly["late"],
            textposition="outside",
            customdata=hourly["late_pct"],
            hovertemplate="Pukul %{x}.00<br>%{y} pesanan terlambat (%{customdata:.1f}%)<extra></extra>",
        )
    )
    fig.update_xaxes(tickmode="linear", tick0=16, dtick=1, ticksuffix=":00")
    fig.update_yaxes(title_text="Pesanan terlambat")
    return _layout(fig, 300, "Keterlambatan per jam", legend=False)


def fig_table_type(tables: pd.DataFrame) -> go.Figure:
    df = tables.groupby("table_type").agg(util=("util_pct", "mean"), n=("table_id", "count")).reset_index()
    fig = go.Figure(
        go.Bar(
            x=df["table_type"],
            y=df["util"],
            marker_color=BRAND["secondary"],
            text=[f"{v:.1f}%" for v in df["util"]],
            textposition="outside",
            customdata=df["n"],
            hovertemplate="%{x}<br>Rata-rata pemakaian %{y:.1f}%<br>%{customdata} meja<extra></extra>",
        )
    )
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return _layout(fig, 300, "Pemakaian meja per tipe", legend=False)


def fig_words(words: pd.DataFrame) -> go.Figure:
    df = words.sort_values("count")
    fig = go.Figure(
        go.Bar(
            x=df["count"],
            y=df["word"],
            orientation="h",
            marker_color=BRAND["secondary"],
            text=df["count"],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x} kali<extra></extra>",
        )
    )
    fig.update_xaxes(showticklabels=False, range=[0, df["count"].max() * 1.18])
    return _layout(fig, 500, "Kata yang paling sering muncul di ulasan", legend=False)


def fig_heatmap(data: dict) -> go.Figure:
    done = M.completed(data["orders"])
    table = done.pivot_table(index="day_name", columns="hour", values="order_id", aggfunc="count", fill_value=0)
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    table = table.reindex(order).fillna(0)
    fig = go.Figure(
        go.Heatmap(
            z=table.values,
            x=[f"{h}:00" for h in table.columns],
            y=DAY_LABELS,
            colorscale=[[0, "#FFF6E9"], [0.35, "#E9C46A"], [0.7, "#E09F3E"], [1, "#9E2A2B"]],
            hovertemplate="%{y} %{x}<br>%{z} pesanan<extra></extra>",
            colorbar=dict(title="Pesanan", thickness=12, len=0.8),
        )
    )
    fig.update_xaxes(title_text="Jam")
    return _layout(fig, 360, "Kepadatan pesanan per hari dan jam", legend=False)