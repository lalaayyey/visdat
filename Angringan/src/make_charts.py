"""Membuat grafik PNG, diagram, dan berkas fakta untuk laporan."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.ticker import FuncFormatter
from wordcloud import WordCloud

from . import load
from . import metrics as M

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

PRIMARY = "#1F3A5F"
SECONDARY = "#E09F3E"
ACCENT = "#9E2A2B"
SUCCESS = "#2A9D8F"
WARNING = "#E9C46A"
DANGER = "#C1121F"
NEUTRAL = "#FFF6E9"
MUTED = "#6C757D"
INK = "#1D1D1B"
LIGHT = "#EEF0F3"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "figure.facecolor": "#FFFDF8",
        "axes.facecolor": "#FFFDF8",
        "savefig.facecolor": "#FFFDF8",
        "axes.edgecolor": "#D9DEE7",
        "axes.labelcolor": "#4A5563",
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.grid": True,
        "grid.color": LIGHT,
        "grid.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlecolor": PRIMARY,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "font.size": 9,
    }
)


def juta(x, _=None):
    return f"{x / 1_000_000:.1f} jt"


def ribu(x, _=None):
    return f"{x / 1_000:.0f} rb"


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / name, dpi=190, bbox_inches="tight")
    plt.close(fig)


def rounded(ax, x, y, w, h, text, fc="white", ec=PRIMARY, tc=INK, size=8.5, weight="normal", align="center"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.2", linewidth=1.1, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=tc, weight=weight, zorder=3, linespacing=1.35)
    return box


def arrow(ax, start, end, color=MUTED, rad=0.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, linewidth=1.1, color=color, connectionstyle=f"arc3,rad={rad}", zorder=1))


def chart_revenue(daily: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 3.9))
    x = daily["order_date_ts"]
    ax.plot(x, daily["revenue"], color=PRIMARY, lw=2.1, marker="o", ms=3.2, label="Revenue harian")
    ax.plot(x, daily["revenue"].rolling(7, min_periods=1).mean(), color=SECONDARY, lw=2, ls="--", label="Rata-rata 7 hari")
    ax.fill_between(x, daily["revenue"], color=PRIMARY, alpha=0.06)
    for _, row in daily[daily["day_name"].isin(["Saturday", "Sunday"])].iterrows():
        ax.axvspan(row["order_date_ts"] - pd.Timedelta(hours=11), row["order_date_ts"] + pd.Timedelta(hours=11), color=SECONDARY, alpha=0.07, lw=0)
    best = daily.loc[daily["revenue"].idxmax()]
    worst = daily.loc[daily["revenue"].idxmin()]
    ax.set_ylim(0, daily["revenue"].max() * 1.24)
    ax.annotate(f"Tertinggi\n{M._id_date(best['order_date'])}\nRp {best['revenue']:,.0f}".replace(",", "."), xy=(best["order_date_ts"], best["revenue"]), xytext=(0, 16), textcoords="offset points", ha="center", fontsize=7.5, color=PRIMARY, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.annotate(f"Terendah\n{M._id_date(worst['order_date'])}\nRp {worst['revenue']:,.0f}".replace(",", "."), xy=(worst["order_date_ts"], worst["revenue"]), xytext=(0, -34), textcoords="offset points", ha="center", fontsize=7.5, color=ACCENT, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.yaxis.set_major_formatter(FuncFormatter(juta))
    ax.set_ylabel("Revenue (juta Rp)")
    ax.set_title("Revenue harian Angkringan Senja, 1–30 Oktober 2026", loc="left")
    ax.legend(frameon=False, loc="lower left", fontsize=8)
    ax.margins(x=0.02)
    fig.autofmt_xdate(rotation=35)
    save(fig, "line_revenue_harian.png")


def chart_branch(branch: pd.DataFrame) -> None:
    df = branch.sort_values("revenue")
    fig, ax = plt.subplots(figsize=(8, 3.1))
    bars = ax.barh(df["short_name"], df["revenue"], color=[PRIMARY, SECONDARY, ACCENT][: len(df)], height=0.55)
    for bar, val, share in zip(bars, df["revenue"], df["share_pct"]):
        ax.text(val + 120_000, bar.get_y() + bar.get_height() / 2, f"Rp {val:,.0f} ({share:.1f}%)".replace(",", "."), va="center", fontsize=8, color=INK)
    ax.xaxis.set_major_formatter(FuncFormatter(juta))
    ax.set_xlim(0, df["revenue"].max() * 1.32)
    ax.set_xlabel("Revenue (juta Rp)")
    ax.set_title("Revenue per cabang", loc="left")
    ax.grid(axis="y", visible=False)
    save(fig, "bar_revenue_cabang.png")


def chart_channel(channel: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    colors = {"Dine-in": PRIMARY, "Takeaway": SECONDARY, "Delivery": ACCENT}
    vals = channel["revenue"].values
    labels = channel["channel"].values
    wedges, texts, autotexts = ax.pie(
        vals,
        labels=labels,
        colors=[colors.get(l, PRIMARY) for l in labels],
        autopct=lambda p: f"{p:.1f}%",
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.42, edgecolor="#FFFDF8", linewidth=2),
        textprops=dict(fontsize=8.5, color=INK),
        pctdistance=0.79,
    )
    for t in autotexts:
        t.set_fontsize(8)
        t.set_color("white" if t.get_text() in ("57.0%", "28.2%") else INK)
    ax.text(0, 0.08, f"Rp {vals.sum()/1e6:.1f} jt".replace(".", ","), ha="center", va="center", fontsize=11, weight="bold", color=PRIMARY)
    ax.text(0, -0.12, "total revenue", ha="center", va="center", fontsize=7.5, color=MUTED)
    ax.set_title("Komposisi revenue per kanal", loc="left")
    save(fig, "donut_channel.png")


def chart_menu(menus: pd.DataFrame) -> None:
    top = menus.nlargest(10, "qty").sort_values("qty")
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.barh(top["menu_name"], top["qty"], color=SECONDARY, height=0.62)
    for bar, val in zip(bars, top["qty"]):
        ax.text(val + 4, bar.get_y() + bar.get_height() / 2, f"{val:.0f}", va="center", fontsize=8)
    ax.set_xlim(0, top["qty"].max() * 1.12)
    ax.set_xlabel("Porsi terjual")
    ax.set_title("10 menu terlaris berdasarkan jumlah porsi", loc="left")
    ax.grid(axis="y", visible=False)
    save(fig, "bar_menu_terlaris.png")

    top_rev = menus.nlargest(10, "revenue").sort_values("revenue")
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.barh(top_rev["menu_name"], top_rev["revenue"], color=PRIMARY, height=0.62)
    for bar, val in zip(bars, top_rev["revenue"]):
        ax.text(val + 40_000, bar.get_y() + bar.get_height() / 2, f"Rp {val/1e6:.2f} jt".replace(".", ","), va="center", fontsize=8)
    ax.xaxis.set_major_formatter(FuncFormatter(juta))
    ax.set_xlim(0, top_rev["revenue"].max() * 1.22)
    ax.set_xlabel("Revenue (juta Rp)")
    ax.set_title("10 menu dengan revenue tertinggi", loc="left")
    ax.grid(axis="y", visible=False)
    save(fig, "bar_menu_revenue.png")


def chart_category(cat: pd.DataFrame) -> None:
    df = cat.sort_values("revenue")
    fig, ax = plt.subplots(figsize=(8, 3.2))
    bars = ax.barh(df["category"], df["revenue"], color=[PRIMARY, SECONDARY, ACCENT, SUCCESS, "#7B6D8D"][: len(df)], height=0.6)
    for bar, val, margin in zip(bars, df["revenue"], df["margin_pct"]):
        ax.text(val + 60_000, bar.get_y() + bar.get_height() / 2, f"Rp {val/1e6:.2f} jt · margin {margin:.1f}%", va="center", fontsize=8)
    ax.xaxis.set_major_formatter(FuncFormatter(juta))
    ax.set_xlim(0, df["revenue"].max() * 1.38)
    ax.set_xlabel("Revenue (juta Rp)")
    ax.set_title("Revenue dan margin per kategori menu", loc="left")
    ax.grid(axis="y", visible=False)
    save(fig, "bar_kategori_revenue.png")


def chart_prep(data: dict) -> None:
    done = M.completed(data["orders"])
    fig, ax = plt.subplots(figsize=(8, 3.8))
    sns.histplot(done["preparation_time_min"], bins=18, kde=True, color=SECONDARY, edgecolor="white", linewidth=0.8, ax=ax)
    mean = done["preparation_time_min"].mean()
    ax.axvline(20, color=DANGER, ls="--", lw=1.5, label="Batas terlambat 20 menit")
    ax.axvline(mean, color=PRIMARY, ls=":", lw=1.6, label=f"Rata-rata {mean:.1f} menit")
    ax.set_xlabel("Waktu persiapan (menit)")
    ax.set_ylabel("Jumlah pesanan")
    ax.set_title("Distribusi waktu persiapan pesanan selesai", loc="left")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "hist_waktu_persiapan.png")

    names = data["branches"].set_index("branch_id")["branch_name"].str.split(" - ").str[-1]
    box = done.assign(cabang=done["branch_id"].map(names))
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    sns.boxplot(data=box, x="cabang", y="preparation_time_min", hue="cabang", palette=[PRIMARY, SECONDARY, ACCENT], ax=ax, width=0.5, linewidth=1, legend=False)
    ax.axhline(20, color=DANGER, ls="--", lw=1.3)
    ax.text(2.42, 20.4, "20 menit", color=DANGER, fontsize=7.5)
    ax.set_xlabel("")
    ax.set_ylabel("Menit")
    ax.set_title("Sebaran waktu persiapan per cabang", loc="left")
    save(fig, "box_prep_cabang.png")


def chart_scatter(menus: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    colors = {"Makanan": PRIMARY, "Minuman": SECONDARY, "Sate": ACCENT, "Camilan": SUCCESS, "Gorengan & Lauk": "#7B6D8D"}
    for cat, sub in menus.groupby("category"):
        ax.scatter(sub["selling_price"], sub["margin_pct"], s=28 + sub["qty"] * 0.9, color=colors.get(cat, PRIMARY), alpha=0.85, edgecolor="white", linewidth=1.2, label=cat, zorder=3)
    offsets = {
        "Tempe Bacem": (5, 7, "left"),
        "Tahu Bacem": (5, 7, "left"),
        "Sate Usus": (5, 7, "left"),
        "Bakwan Jagung": (-6, 8, "right"),
        "Sate Bakso": (5, -13, "left"),
        "Sate Telur Puyuh": (5, -13, "left"),
        "Es Teh Manis": (5, 7, "left"),
        "Sate Kulit": (5, 7, "left"),
        "Sate Ati Ampela": (5, -13, "left"),
        "Teh Kampul": (5, -13, "left"),
        "Nasi Kucing Sambal": (5, 7, "left"),
        "Wedang Jahe": (-6, 8, "right"),
        "Jeruk Peras": (5, -13, "left"),
        "Singkong Goreng": (5, -13, "left"),
        "Nasi Kucing Teri": (5, 7, "left"),
        "Susu Jahe": (-6, 8, "right"),
        "Kopi Joss": (5, -13, "left"),
        "Roti Bakar": (-6, 8, "right"),
        "Pisang Bakar Cokelat": (5, -13, "left"),
        "Kopi Susu Gula Aren": (5, 7, "left"),
        "Mie Dok-Dok": (-7, -13, "right"),
        "Nasi Bakar Ayam": (-7, -13, "right"),
    }
    for _, r in menus.iterrows():
        dx, dy, ha = offsets.get(r["menu_name"], (4, 5, "left"))
        ax.annotate(r["menu_name"], (r["selling_price"], r["margin_pct"]), xytext=(dx, dy), textcoords="offset points", fontsize=6.6, color="#4A5563", ha=ha)
    ax.axhline(M.TARGET["menu_margin"], color=DANGER, ls="--", lw=1.3)
    ax.text(8600, M.TARGET["menu_margin"] + 0.8, "Target margin 55%", color=DANGER, fontsize=7.5)
    ax.set_xlim(2300, 16200)
    ax.set_ylim(47, 78)
    ax.xaxis.set_major_formatter(FuncFormatter(ribu))
    ax.set_xlabel("Harga jual (ribu Rp)")
    ax.set_ylabel("Margin kotor (%)")
    ax.set_title("Hubungan harga jual dan margin tiap menu", loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=5, handletextpad=0.3, columnspacing=1.1)
    save(fig, "scatter_harga_margin.png")


def chart_heatmap(data: dict) -> None:
    done = M.completed(data["orders"])
    table = done.pivot_table(index="day_name", columns="hour", values="order_id", aggfunc="count", fill_value=0)
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    labels = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    table = table.reindex(order).fillna(0)
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    sns.heatmap(table, cmap="YlOrBr", annot=True, fmt=".0f", linewidths=1, linecolor="#FFFDF8", cbar_kws={"label": "Pesanan", "shrink": 0.8}, ax=ax, annot_kws={"fontsize": 6.8})
    ax.set_yticklabels(labels, rotation=0)
    ax.set_xticklabels([f"{h}:00" for h in table.columns], rotation=0)
    ax.set_xlabel("Jam pesanan")
    ax.set_ylabel("")
    ax.set_title("Kepadatan pesanan per hari dan jam", loc="left")
    save(fig, "heatmap_jam_hari.png")


def chart_inventory(inv: pd.DataFrame) -> None:
    pivot = inv.pivot_table(index="branch_short", columns="stock_status", values="inventory_id", aggfunc="count", fill_value=0)
    for col in ["Aman", "Menipis", "Kritis"]:
        if col not in pivot:
            pivot[col] = 0
    pivot = pivot[["Aman", "Menipis", "Kritis"]]
    fig, ax = plt.subplots(figsize=(7.8, 3.2))
    bottom = np.zeros(len(pivot))
    colors = {"Aman": SUCCESS, "Menipis": WARNING, "Kritis": DANGER}
    for col in pivot.columns:
        ax.bar(pivot.index, pivot[col], bottom=bottom, color=colors[col], label=col, width=0.55)
        for i, val in enumerate(pivot[col]):
            if val:
                ax.text(i, bottom[i] + val / 2, f"{int(val)}", ha="center", va="center", fontsize=8, color="white" if col != "Menipis" else INK)
        bottom += pivot[col].values
    ax.set_ylabel("Jumlah bahan")
    ax.set_title("Status stok bahan per cabang (snapshot 30 Oktober 2026)", loc="left")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper right")
    ax.grid(axis="x", visible=False)
    save(fig, "bar_inventory_status.png")


def chart_rating(fb: dict) -> None:
    dist = fb["distribution"]
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    colors = [DANGER, DANGER, WARNING, SUCCESS, PRIMARY]
    bars = ax.bar([f"{int(r)} bintang" for r in dist["rating"]], dist["count"], color=colors, width=0.55)
    for bar, count, share in zip(bars, dist["count"], dist["share_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, count + 3, f"{int(count)}\n({share:.1f}%)", ha="center", va="bottom", fontsize=7.5)
    ax.set_ylim(0, dist["count"].max() * 1.25)
    ax.set_ylabel("Jumlah ulasan")
    ax.set_title("Distribusi rating pelanggan (369 ulasan)", loc="left")
    ax.grid(axis="x", visible=False)
    save(fig, "bar_rating.png")


def chart_payment(data: dict) -> None:
    pay = M.payment_summary(data)
    disc = M.discount_summary(data)
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axes[0]
    colors = {"QRIS": PRIMARY, "Tunai": SECONDARY, "Transfer": ACCENT}
    pay2 = pay.sort_values("revenue")
    bars = ax.barh(pay2["payment_method"], pay2["revenue"], color=[colors.get(v, PRIMARY) for v in pay2["payment_method"]], height=0.55)
    for bar, rev, share in zip(bars, pay2["revenue"], pay2["share_pct"]):
        ax.text(bar.get_width() + pay["revenue"].max() * 0.02, bar.get_y() + bar.get_height() / 2,
                f"Rp {rev/1e6:.1f} jt · {share:.1f}%", va="center", fontsize=8)
    ax.set_xlim(0, pay["revenue"].max() * 1.32)
    ax.xaxis.set_major_formatter(FuncFormatter(juta))
    ax.set_title("Revenue per metode pembayaran", loc="left")
    ax.grid(axis="y", visible=False)

    ax = axes[1]
    labels = disc["label"].tolist()
    vals = disc["orders"].tolist()
    palette = [PRIMARY, SECONDARY, SUCCESS]
    bars = ax.bar(labels, vals, color=palette[: len(vals)], width=0.55)
    total = sum(vals)
    for bar, val in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, val + total * 0.012,
                f"{val}\n({val/total*100:.0f}%)", ha="center", va="bottom", fontsize=7.5)
    ax.set_ylim(0, max(vals) * 1.22)
    ax.set_ylabel("Jumlah pesanan")
    ax.set_title("Pemakaian diskon", loc="left")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    save(fig, "bar_pembayaran_diskon.png")


def chart_wordcloud(words: pd.DataFrame) -> None:
    palette = [PRIMARY, SECONDARY, ACCENT, SUCCESS, "#7B6D8D"]

    def color_func(word, **kwargs):
        return palette[sum(map(ord, word)) % len(palette)]

    cloud = WordCloud(width=1200, height=520, background_color="#FFFDF8", max_words=90, prefer_horizontal=0.95, color_func=color_func)
    cloud.generate_from_frequencies(dict(zip(words["word"], words["count"])))
    fig, ax = plt.subplots(figsize=(9, 4.1))
    ax.imshow(cloud, interpolation="bilinear")
    ax.axis("off")
    ax.set_title("Kata yang paling sering muncul pada ulasan pelanggan", loc="left")
    save(fig, "wordcloud_ulasan.png")


def diagram_flow() -> None:
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 44)
    ax.axis("off")
    steps = [
        ("1. Pesanan masuk", "Dine-in, takeaway,\ndelivery via kasir"),
        ("2. Cek bahan", "Stok & resep\ndiverifikasi"),
        ("3. Persiapan", "Dapur memasak\nsesuai tiket"),
        ("4. Pemeriksaan", "Pesanan siap &\ndicek kelengkapannya"),
        ("5. Antar / saji", "Pelayan mengantar\nke meja"),
        ("6. Bayar & ulasan", "QRIS, tunai, transfer;\nfeedback pelanggan"),
    ]
    coords = [(2, 24), (35, 24), (68, 24), (68, 4), (35, 4), (2, 4)]
    for (title, sub), (x, y) in zip(steps, coords):
        rounded(ax, x, y, 27, 15, "", fc="white", ec=PRIMARY)
        ax.text(x + 13.5, y + 10.3, title, ha="center", va="center", fontsize=9, weight="bold", color=PRIMARY)
        ax.text(x + 13.5, y + 5.2, sub, ha="center", va="center", fontsize=7.2, color="#4A5563")
    arrow(ax, (29.5, 31.5), (34.2, 31.5), PRIMARY)
    arrow(ax, (62.5, 31.5), (67.2, 31.5), PRIMARY)
    arrow(ax, (81.5, 23.5), (81.5, 19.5), PRIMARY)
    arrow(ax, (67.2, 11.5), (62.5, 11.5), PRIMARY)
    arrow(ax, (34.2, 11.5), (29.5, 11.5), PRIMARY)
    ax.add_patch(Rectangle((0.5, 20.4), 98.5, 0.2, color=WARNING, alpha=0.7))
    ax.text(50, 40.5, "Alur proses pesanan Angkringan Senja", ha="center", fontsize=13, weight="bold", color=PRIMARY)
    ax.text(50, 37.2, "Keterlambatan diukur dari pesanan masuk sampai tahap 4 (siap & diperiksa), batas 20 menit", ha="center", fontsize=7.8, color=MUTED)
    save(fig, "alur_proses_pesanan.png")


def diagram_map(data: dict) -> None:
    branches = data["branches"].copy()
    branch = M.branch_summary(data).set_index("branch_id")
    branches["revenue"] = branches["branch_id"].map(branch["revenue"])
    branches["share"] = branches["branch_id"].map(branch["share_pct"])
    fig, ax = plt.subplots(figsize=(8.2, 5))
    ax.set_facecolor("#F4EFE4")
    ax.add_patch(Rectangle((100.30, -1.02), 0.06, 0.16, color="#CFE6F2", zorder=0))
    ax.plot([100.33, 100.345, 100.36, 100.355, 100.37], [-1.02, -0.985, -0.955, -0.925, -0.89], color="#8BB8CC", lw=2, zorder=1)
    ax.text(100.313, -0.952, "Samudra\nHindia", fontsize=7.5, color="#6E93A3", ha="center")
    roads = [
        [(100.36, -0.9087), (100.383, -0.9475)],
        [(100.383, -0.9475), (100.4593, -0.9148)],
        [(100.36, -0.9087), (100.47, -0.93)],
    ]
    for road in roads:
        ax.plot([p[0] for p in road], [p[1] for p in road], color="white", lw=5, zorder=1)
        ax.plot([p[0] for p in road], [p[1] for p in road], color="#D8CDBA", lw=1.2, ls="--", zorder=1)
    sizes = branches["revenue"] / branches["revenue"].max() * 900 + 120
    colors = [PRIMARY, SECONDARY, ACCENT]
    ax.scatter(branches["longitude"], branches["latitude"], s=sizes, color=colors, alpha=0.9, edgecolor="white", linewidth=2, zorder=3)
    offsets = {"BR001": (0.006, -0.012), "BR002": (-0.005, 0.009), "BR003": (0.006, 0.01)}
    for _, r in branches.iterrows():
        dx, dy = offsets.get(r["branch_id"], (0.005, 0.005))
        short = r["branch_name"].split(" - ")[-1]
        ax.annotate(
            f"{short}\nRp {r['revenue']/1e6:.2f} jt ({r['share']:.1f}%)",
            (r["longitude"], r["latitude"]),
            xytext=(r["longitude"] + dx, r["latitude"] + dy),
            fontsize=7.6,
            color=INK,
            ha="left" if dx > 0 else "right",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8),
            zorder=4,
        )
    for name, lon, lat in [("Pauh", 100.455, -0.895), ("Padang Utara", 100.365, -0.899), ("Padang Timur", 100.39, -0.955)]:
        ax.text(lon, lat, name, fontsize=7, color="#8A7B63", style="italic")
    ax.set_xlim(100.33, 100.485)
    ax.set_ylim(-0.975, -0.885)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(color="white", lw=0.8)
    ax.set_title("Peta sebaran cabang Angkringan Senja di Kota Padang", loc="left")
    ax.text(100.332, -0.971, "Peta skematis untuk latihan visualisasi; bukan untuk navigasi.", fontsize=6.8, color=MUTED)
    save(fig, "peta_cabang.png")


def diagram_erd() -> None:
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 64)
    ax.axis("off")
    boxes = {
        "branches\n(branch_id)": (2, 44, 20, 10),
        "orders\n(order_id, branch_id,\ntable_id, staff_id)": (30, 44, 28, 12),
        "order_items\n(order_item_id, order_id,\nmenu_id)": (66, 44, 29, 12),
        "menu\n(menu_id)": (66, 22, 29, 10),
        "menu_cost\n(menu_id)": (66, 5, 29, 8),
        "feedback\n(feedback_id, order_id)": (30, 26, 22, 8),
        "tables\n(table_id, branch_id)": (2, 26, 20, 8),
        "inventory\n(inventory_id, branch_id)": (2, 9, 20, 8),
        "staff\n(staff_id, branch_id)": (30, 9, 28, 8),
    }
    for text, (x, y, w, h) in boxes.items():
        rounded(ax, x, y, w, h, text, fc="white", ec=PRIMARY, size=7.4)
    relations = [
        ((22, 50), (30, 51), "1—N", 0.06),
        ((12, 44), (12, 34), "1—N", 0.0),
        ((18, 44), (34, 17), "1—N", 0.0),
        ((41, 44), (41, 34), "1—N", 0.0),
        ((58, 50), (66, 50), "1—N", 0.0),
        ((80, 32), (80, 44), "1—N", 0.0),
        ((80, 22), (80, 13), "1—N", 0.0),
    ]
    for start, end, label, rad in relations:
        arrow(ax, start, end, color="#9AA5B1", rad=rad)
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        ax.text(mx + 1.0, my + 1.0, label, fontsize=6.5, color=MUTED, bbox=dict(boxstyle="round,pad=0.1", fc="#FFFDF8", ec="none"))
    ax.plot([2, 0.5, 0.5], [46, 46, 13], color="#9AA5B1", lw=1.1, clip_on=False, zorder=1)
    arrow(ax, (0.5, 13), (2, 13), color="#9AA5B1")
    ax.text(1.4, 30, "1—N", fontsize=6.5, color=MUTED, rotation=90, va="center")
    ax.plot([58, 61, 61], [13, 13, 47], color="#9AA5B1", lw=1.1, zorder=1)
    arrow(ax, (61, 47), (58, 47), color="#9AA5B1")
    ax.text(59.6, 30, "1—N", fontsize=6.5, color=MUTED, rotation=90, va="center")
    ax.text(50, 61, "Relasi antar tabel dataset Angkringan Senja", ha="center", fontsize=13, weight="bold", color=PRIMARY)
    ax.text(50, 58.2, "Sembilan tabel CSV; kunci utama dan kunci asing ditulis di dalam kotak", ha="center", fontsize=7.8, color=MUTED)
    save(fig, "diagram_erd.png")


def diagram_usecase() -> None:
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((28, 6), 44, 48, boxstyle="round,pad=0.6,rounding_size=1.5", edgecolor=PRIMARY, facecolor="#FBF6EC", lw=1.2))
    ax.text(50, 56.5, "Sistem Dashboard Angkringan Senja", ha="center", fontsize=10.5, weight="bold", color=PRIMARY)
    usecases = [
        ("Melihat KPI & insight", 50, 49),
        ("Memfilter data", 50, 43),
        ("Memantau pesanan", 50, 37),
        ("Mengelola meja", 50, 31),
        ("Memantau dapur", 50, 25),
        ("Mengelola stok", 50, 19),
        ("Menganalisis menu & profit", 50, 13),
    ]
    for text, x, y in usecases:
        ax.add_patch(plt.matplotlib.patches.Ellipse((x, y), 36, 4.6, facecolor="white", edgecolor=SECONDARY, lw=1.1, zorder=2))
        ax.text(x, y, text, ha="center", va="center", fontsize=7.6, zorder=3)
    actors = [
        ("Manajer", 10, 45, [0, 1, 2, 3]),
        ("Pemilik", 10, 18, [0, 6]),
        ("Kepala Dapur", 90, 42, [1, 4]),
        ("Pramusaji", 90, 28, [1, 3]),
        ("Pengadaan", 90, 14, [1, 5]),
    ]
    for name, x, y, links in actors:
        ax.add_patch(plt.Circle((x, y + 2.2), 1.5, fill=False, lw=1.2, edgecolor=PRIMARY))
        ax.plot([x, x], [y + 0.7, y - 2.2], color=PRIMARY, lw=1.2)
        ax.plot([x - 2.2, x + 2.2], [y - 0.3, y - 0.3], color=PRIMARY, lw=1.2)
        ax.plot([x, x - 1.7], [y - 2.2, y - 4.4], color=PRIMARY, lw=1.2)
        ax.plot([x, x + 1.7], [y - 2.2, y - 4.4], color=PRIMARY, lw=1.2)
        ax.text(x, y - 6, name, ha="center", fontsize=8, color=INK, weight="bold")
        for idx in links:
            _, ux, uy = usecases[idx]
            ax.plot([x + (2.4 if x < 50 else -2.4), ux + (-18 if x < 50 else 18)], [y, uy], color="#B9C2CC", lw=0.7, zorder=0)
    ax.text(50, 2, "Garis menghubungkan aktor dengan fungsi utama yang dipakainya", ha="center", fontsize=7.2, color=MUTED)
    save(fig, "diagram_usecase.png")


def diagram_wireframe() -> None:
    fig, ax = plt.subplots(figsize=(9.6, 5.4))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((1, 2), 98, 54, boxstyle="round,pad=0.4,rounding_size=1.5", facecolor="white", edgecolor=PRIMARY, lw=1.2))
    ax.add_patch(Rectangle((1, 2), 17, 54, facecolor="#FBF6EC", edgecolor="none"))
    ax.text(9.5, 52, "SIDEBAR", ha="center", fontsize=8, weight="bold", color=PRIMARY)
    for i, label in enumerate(["Overview", "Orders", "Tables", "Kitchen", "Inventory", "Sales", "Profit"]):
        ax.add_patch(FancyBboxPatch((3, 45.2 - i * 4.6), 13, 3, boxstyle="round,pad=0.15,rounding_size=0.6", facecolor="#FFFDF8" if i else "#F3E3C3", edgecolor="#D8CDBA", lw=0.6))
        ax.text(9.5, 46.7 - i * 4.6, label, ha="center", fontsize=6.3, color=PRIMARY if i == 0 else MUTED, weight="bold" if i == 0 else "normal")
    ax.text(19.5, 51.2, "OVERVIEW", fontsize=11, weight="bold", color=PRIMARY)
    ax.text(19.5, 48.6, "Periode · cabang · kanal", fontsize=6.5, color=MUTED)
    for i in range(8):
        x = 19.5 + (i % 4) * 19.6
        y = 39.0 - (i // 4) * 8.4
        ax.add_patch(FancyBboxPatch((x, y), 18.2, 7.2, boxstyle="round,pad=0.2,rounding_size=1", facecolor="white", edgecolor=SECONDARY, lw=0.8))
        ax.text(x + 1.2, y + 5.3, f"KPI {i+1}", fontsize=6, color=MUTED)
        ax.text(x + 1.2, y + 2.3, "nilai", fontsize=8.5, color=PRIMARY, weight="bold")
    ax.add_patch(FancyBboxPatch((19.5, 20.8), 37.5, 8.6, boxstyle="round,pad=0.2,rounding_size=1", facecolor="#FFF8E4", edgecolor=WARNING, lw=0.9))
    ax.text(20.7, 28.2, "INSIGHT OTOMATIS", fontsize=6.5, weight="bold", color="#8A6D1F")
    for i in range(3):
        ax.add_patch(Rectangle((20.7, 23.7 - i * 1.7), 35, 1.2, facecolor="white", edgecolor="#EAD9A8", lw=0.5))
    ax.add_patch(FancyBboxPatch((58.5, 20.8), 38, 8.6, boxstyle="round,pad=0.2,rounding_size=1", facecolor="#F7FAFC", edgecolor="#C9D4E0", lw=0.8))
    ax.text(77.5, 28.2, "TREN REVENUE", fontsize=6.2, ha="center", color=MUTED)
    ax.plot([61, 66, 71, 76, 81, 86, 91, 95], [22.5, 24.5, 23.4, 25.8, 24.8, 26.2, 25.4, 26.6], color=PRIMARY, lw=1.5)
    ax.add_patch(FancyBboxPatch((19.5, 11.5), 24, 7.8, boxstyle="round,pad=0.2,rounding_size=1", facecolor="#F7FAFC", edgecolor="#C9D4E0", lw=0.8))
    ax.text(31.5, 18.0, "REVENUE CABANG", fontsize=6, ha="center", color=MUTED)
    for i, h in enumerate([2.2, 4.0, 3.0]):
        ax.add_patch(Rectangle((23.5 + i * 5.4, 12.6), 3.2, h, color=[PRIMARY, SECONDARY, ACCENT][i]))
    ax.add_patch(FancyBboxPatch((45.2, 11.5), 24, 7.8, boxstyle="round,pad=0.2,rounding_size=1", facecolor="#F7FAFC", edgecolor="#C9D4E0", lw=0.8))
    ax.text(57.2, 18.0, "KANAL", fontsize=6, ha="center", color=MUTED)
    ax.add_patch(plt.matplotlib.patches.Wedge((57.2, 14.6), 2.4, 20, 340, width=1.0, facecolor=SECONDARY))
    ax.add_patch(FancyBboxPatch((70.9, 11.5), 25.6, 7.8, boxstyle="round,pad=0.2,rounding_size=1", facecolor="#F7FAFC", edgecolor="#C9D4E0", lw=0.8))
    ax.text(83.7, 18.0, "PETA CABANG", fontsize=6, ha="center", color=MUTED)
    ax.scatter([78, 86, 91], [13.9, 15.1, 13.4], s=[60, 100, 45], color=[PRIMARY, SECONDARY, ACCENT], edgecolor="white")
    ax.add_patch(FancyBboxPatch((19.5, 3.2), 76.9, 7, boxstyle="round,pad=0.2,rounding_size=1", facecolor="#F7FAFC", edgecolor="#C9D4E0", lw=0.8))
    ax.text(57.9, 6.7, "PANEL BAWAH: word cloud / top menu / tabel pesanan", fontsize=6.2, ha="center", color=MUTED)
    ax.text(50, 0.2, "Wireframe low-fidelity halaman Overview", ha="center", fontsize=9, color=MUTED)
    save(fig, "wireframe_overview.png")


def diagram_architecture() -> None:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 36)
    ax.axis("off")
    steps = [
        ("Dataset CSV", "9 tabel sintetis\n1.000 pesanan"),
        ("Pembersihan", "validasi duplikat,\nmissing, total"),
        ("Satu sumber metrik", "src/metrics.py\nKPI + insight"),
        ("Visualisasi", "Plotly interaktif\nMatplotlib statis"),
        ("Dashboard", "Streamlit 7 halaman\nHTML mandiri"),
        ("Pengguna", "manajer, dapur,\npramusaji, pengadaan,\npemilik"),
    ]
    xs = [1, 17.5, 34, 50.5, 67, 83.5]
    for (title, sub), x in zip(steps, xs):
        rounded(ax, x, 12, 14.5, 13, "", fc="white", ec=PRIMARY)
        ax.text(x + 7.25, 21.2, title, ha="center", va="center", fontsize=8, weight="bold", color=PRIMARY)
        ax.text(x + 7.25, 16.2, sub, ha="center", va="center", fontsize=6.4, color="#4A5563")
    for x in xs[:-1]:
        arrow(ax, (x + 15.2, 18.5), (x + 17.1, 18.5), SECONDARY)
    ax.add_patch(FancyBboxPatch((9, 2), 82, 5.2, boxstyle="round,pad=0.25,rounding_size=1", facecolor="#FBF6EC", edgecolor="#E4D6BC", lw=0.8))
    ax.text(50, 4.6, "Semua angka pada laporan, dashboard, dan notebook berasal dari perhitungan yang sama", ha="center", fontsize=7.2, color="#6B5B3E")
    ax.text(50, 31.5, "Arsitektur sistem dashboard Angkringan Senja", ha="center", fontsize=13, weight="bold", color=PRIMARY)
    save(fig, "arsitektur_sistem.png")


def diagram_sitemap() -> None:
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 30)
    ax.axis("off")
    rounded(ax, 37, 22, 26, 6, "Dashboard Angkringan Senja", fc=PRIMARY, ec=PRIMARY, tc="white", size=8.5, weight="bold")
    pages = [
        ("Overview", "KPI & insight"),
        ("Orders", "pesanan"),
        ("Tables", "meja"),
        ("Kitchen", "dapur"),
        ("Inventory", "stok"),
        ("Sales", "menu"),
        ("Profit &\nCustomer", "margin & ulasan"),
    ]
    for i, (title, sub) in enumerate(pages):
        x = 1 + i * 14.1
        ax.plot([50, x + 6.2], [22, 16.7], color="#B9C2CC", lw=0.8)
        rounded(ax, x, 9.5, 12.4, 7, "", fc="white", ec=SECONDARY)
        ax.text(x + 6.2, 14.2, title, ha="center", va="center", fontsize=6.9, weight="bold", color=PRIMARY)
        ax.text(x + 6.2, 11.4, sub, ha="center", va="center", fontsize=6, color=MUTED)
    ax.text(50, 5, "Kedalaman navigasi maksimal dua klik: sidebar → halaman → filter global", ha="center", fontsize=7, color=MUTED)
    save(fig, "sitemap.png")


def build_facts(data: dict) -> dict:
    k = M.compute_kpis(data)
    daily = M.daily_summary(data)
    branch = M.branch_summary(data)
    channel = M.channel_summary(data)
    payment = M.payment_summary(data)
    menus = M.menu_summary(data)
    cats = M.category_summary(data)
    tables = M.table_summary(data)
    inv = M.inventory_summary(data)
    fb = M.feedback_summary(data)
    words = M.word_frequencies(data, 30)
    clean = load.clean_and_save()
    done = M.completed(data["orders"])
    line_total = float(data["order_items"][data["order_items"]["order_id"].isin(done["order_id"])]["line_total"].sum())
    validation = {
        "orders_total": len(data["orders"]),
        "orders_completed": len(done),
        "orders_cancelled": len(data["orders"]) - len(done),
        "revenue_total_amount": float(k["revenue"]),
        "revenue_from_items_minus_discount": float(line_total - done["discount"].sum()),
        "difference": float(k["revenue"] - (line_total - done["discount"].sum())),
        "food_cost": float(k["food_cost"]),
        "food_cost_from_menu": float(
            data["order_items"][data["order_items"]["order_id"].isin(done["order_id"])]
            .merge(data["menu"][["menu_id", "food_cost"]], on="menu_id")
            .eval("quantity * food_cost")
            .sum()
        ),
        "late_orders": int(k["late"]),
        "rating_count": int(k["n_feedback"]),
        "customers": int(k["customers"]),
    }
    facts = {
        "clean": clean,
        "kpi": {k2: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k2, v in k.items()},
        "daily": daily.assign(order_date=daily["order_date"].astype(str), order_date_ts=daily["order_date_ts"].astype(str)).to_dict("records"),
        "branch": branch.round(3).to_dict("records"),
        "channel": channel.round(3).to_dict("records"),
        "payment": payment.round(3).to_dict("records"),
        "category": cats.round(3).to_dict("records"),
        "menu": menus.round(3).to_dict("records"),
        "tables": tables.round(3).to_dict("records"),
        "inventory": inv.round(3).to_dict("records"),
        "feedback": {
            "avg": fb["avg"],
            "n": fb["n"],
            "positive_share": fb["positive_share"],
            "corr_prep": fb["corr_prep"],
            "distribution": fb["distribution"].to_dict("records"),
            "by_branch": fb["by_branch"].round(3).to_dict("records"),
            "by_channel": fb["by_channel"].round(3).to_dict("records"),
        },
        "words": words.to_dict("records"),
        "answers": M.build_answers(data).to_dict("records"),
        "insights": M.build_insights(data),
        "staff": M.staff_summary(data).round(3).to_dict("records"),
        "validation": validation,
        "period": {
            "start": str(data["orders"]["order_date"].min()),
            "end": str(data["orders"]["order_date"].max()),
            "days": int(data["orders"]["order_date"].nunique()),
        },
    }
    (ROOT / "reports").mkdir(exist_ok=True)
    with open(ROOT / "reports" / "facts.json", "w", encoding="utf-8") as fh:
        json.dump(facts, fh, ensure_ascii=False, indent=2, default=str)
    return facts


def main() -> None:
    data = load.load_clean()
    daily = M.daily_summary(data)
    menus = M.menu_summary(data)
    chart_revenue(daily)
    chart_branch(M.branch_summary(data))
    chart_channel(M.channel_summary(data))
    chart_menu(menus)
    chart_category(M.category_summary(data))
    chart_prep(data)
    chart_scatter(menus)
    chart_heatmap(data)
    chart_inventory(M.inventory_summary(data))
    chart_rating(M.feedback_summary(data))
    chart_payment(data)
    chart_wordcloud(M.word_frequencies(data, 80))
    diagram_flow()
    diagram_map(data)
    diagram_erd()
    diagram_usecase()
    diagram_wireframe()
    diagram_architecture()
    diagram_sitemap()
    facts = build_facts(data)
    print("Grafik dibuat di", OUT)
    print("KPI:", {k: round(v, 2) if isinstance(v, float) else v for k, v in facts["kpi"].items()})
    print("Validasi:", facts["validation"])


if __name__ == "__main__":
    main()