"""Membangun dashboard HTML mandiri (tanpa server, Plotly di-inline).

Menggunakan identitas visual Angkringan Senja (Navy #1F3A5F, Senja Amber #E09F3E,
Maroon #9E2A2B, Pandan #2A9D8F, Cream #FBF8F3) dengan ergonomi tata letak modern
yang terinspirasi dari referensi dashboard operasional restoran, dan 100% berbasis
data aktual tanpa angka acak maupun nama fiktif.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pandas as pd

from . import load

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard-angkringan-senja.html"
LOGO = ROOT / "assets" / "logo.png"

PLOTLY_CANDIDATES = [
    ROOT / ".venv" / "lib" / "python3.9" / "site-packages" / "plotly" / "package_data" / "plotly.min.js",
    ROOT.parent / ".venv" / "lib" / "python3.9" / "site-packages" / "plotly" / "package_data" / "plotly.min.js",
]
PLOTLY = next((p for p in PLOTLY_CANDIDATES if p.exists()), None)
if not PLOTLY:
    try:
        import plotly
        cand = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
        if cand.exists():
            PLOTLY = cand
    except Exception:
        pass


def build_payload() -> dict:
    data = load.load_clean()
    orders = data["orders"].copy().sort_values("order_datetime")
    items = data["order_items"].copy()
    menus = data["menu"].copy()
    feedback = data["feedback"].copy()
    branches = data["branches"].copy()
    inventory = data["inventory"].copy()
    tables = data["tables"].copy()
    staff = data["staff"].copy()

    branch_rows = [
        [r.branch_id, r.branch_name.split(" - ")[-1], r.branch_name, f"{getattr(r, 'district', '')}, {getattr(r, 'city', '')}"]
        for r in branches.itertuples()
    ]
    menu_rows = [
        [
            r.menu_id,
            r.menu_name,
            r.category,
            float(r.selling_price),
            float(r.food_cost),
            float(getattr(r, "gross_profit_per_item", r.selling_price - r.food_cost)),
            float(getattr(r, "gross_margin_pct", (r.selling_price - r.food_cost) / r.selling_price * 100)),
        ]
        for r in menus.itertuples()
    ]
    order_rows = []
    for r in orders.itertuples():
        order_rows.append([
            r.order_id,
            str(r.order_date),
            r.branch_id,
            r.channel,
            r.payment_method,
            r.order_status,
            float(r.total_amount),
            float(r.preparation_time_min) if pd.notna(r.preparation_time_min) else 0.0,
            r.table_id if isinstance(r.table_id, str) else "",
            r.staff_id,
            int(r.customer_count),
            float(r.discount),
            int(r.hour),
            int(r.day_index),
            float(r.discount / r.subtotal * 100) if r.subtotal else 0.0,
            str(getattr(r, "order_datetime", f"{r.order_date} {r.hour:02d}:00:00")),
        ])
    item_rows = [
        [r.order_id, r.menu_id, int(r.quantity), float(r.line_total), float(r.line_food_cost)]
        for r in items.itertuples()
    ]
    feedback_rows = [
        [r.order_id, int(r.rating), str(r.review_text)]
        for r in feedback.itertuples()
    ]
    inventory_rows = [
        [r.branch_id, r.ingredient_id, r.ingredient_name, r.unit, float(r.current_stock), float(r.minimum_stock),
         float(r.unit_cost), r.stock_status]
        for r in inventory.itertuples()
    ]
    table_rows = [
        [r.table_id, r.branch_id, r.table_type, int(r.seat_capacity), str(r.table_status)]
        for r in tables.itertuples()
    ]
    staff_rows = [
        [r.staff_id, r.staff_name, r.branch_id, r.role, r.employment_status]
        for r in staff.itertuples()
    ]

    return {
        "period": [str(orders["order_date"].min()), str(orders["order_date"].max())],
        "generated": pd.Timestamp.now().strftime("%d %B %Y"),
        "branches": branch_rows,
        "menus": menu_rows,
        "orders": order_rows,
        "items": item_rows,
        "feedback": feedback_rows,
        "inventory": inventory_rows,
        "tables": table_rows,
        "staff": staff_rows,
        "staff_count": int(len(staff)),
    }


def logo_data_uri() -> str:
    if not LOGO.exists():
        return ""
    return "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode("ascii")


CSS = """
:root {
  --navy: #1F3A5F;
  --navy-deep: #152842;
  --navy-ink: #0F1E33;
  --amber: #E09F3E;
  --amber-hover: #C88929;
  --amber-soft: #FFF4E2;
  --amber-border: #F3D5A5;
  --maroon: #9E2A2B;
  --green: #2A9D8F;
  --green-bg: #EAF7F5;
  --green-border: #B5E3DC;
  --orange: #D97706;
  --orange-bg: #FEF7E6;
  --orange-border: #FDE0A6;
  --red: #C1121F;
  --red-bg: #FDF0F1;
  --red-border: #F5C2C6;
  --blue: #2563EB;
  --blue-bg: #EFF6FF;
  --purple: #6D597A;
  --purple-bg: #F3EFF6;

  --bg-app: #F8F5EE;
  --surface: #FFFFFF;
  --surface-warm: #FFFDF9;
  --border: #E8E0D2;
  --border-light: #F2ECE1;
  --ink: #1D1D1B;
  --ink-secondary: #4A525D;
  --muted: #6C757D;
  --light-muted: #9AA1A9;

  --shadow-sm: 0 2px 6px rgba(31, 58, 95, 0.04);
  --shadow-md: 0 6px 18px rgba(31, 58, 95, 0.06);
  --shadow-lg: 0 14px 32px rgba(31, 58, 95, 0.12);
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 16px;
  --radius-xl: 20px;
}

* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg-app);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", Helvetica, Arial, sans-serif;
  font-size: 13.5px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}
h1, h2, .serif { font-family: Georgia, "Times New Roman", serif; }

.app {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  min-height: 100vh;
}

/* SIDEBAR DENGAN IDENTITAS ANGKRINGAN SENJA */
aside.sidebar {
  background: linear-gradient(180deg, var(--navy) 0%, var(--navy-deep) 65%, var(--navy-ink) 100%);
  color: #fff;
  padding: 20px 14px 16px;
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: 14px;
  overflow-y: auto;
  border-right: 1px solid rgba(255,255,255,0.08);
}
.side-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 4px 6px 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}
.side-brand img {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: #FFF6E9;
  padding: 3px;
  flex: none;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.side-brand-titles b {
  display: block;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 15.5px;
  font-weight: 700;
  color: #FFF6E9;
  line-height: 1.2;
}
.side-brand-titles span {
  display: block;
  font-size: 11px;
  color: #B8C7DB;
  margin-top: 2px;
}

.side-label {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: #8BA2BE;
  margin: 4px 8px -4px;
}

nav.sidenav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
nav.sidenav .tab {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  background: transparent;
  border: 0;
  color: #D5E0EE;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  text-align: left;
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}
nav.sidenav .tab .tab-main {
  display: flex;
  align-items: center;
  gap: 10px;
}
nav.sidenav .tab svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
  opacity: 0.85;
}
nav.sidenav .tab:hover {
  background: rgba(255, 255, 255, 0.09);
  color: #FFFFFF;
}
nav.sidenav .tab.active {
  background: var(--amber);
  color: #231808;
  font-weight: 700;
  box-shadow: 0 4px 14px rgba(224, 159, 62, 0.35);
}
nav.sidenav .tab.active svg { opacity: 1; stroke: #231808; }
nav.sidenav .tab-badge {
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.14);
  color: #fff;
}
nav.sidenav .tab.active .tab-badge {
  background: rgba(35, 24, 8, 0.16);
  color: #231808;
}
nav.sidenav .tab-badge.badge-alert {
  background: var(--red);
  color: #fff;
}

.side-footer {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.side-branch-card {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: var(--radius-md);
  padding: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
}
.side-branch-card .branch-avatar {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: rgba(224, 159, 62, 0.22);
  color: var(--amber);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  flex: none;
}
.side-branch-card .branch-info b {
  display: block;
  font-size: 12px;
  color: #fff;
}
.side-branch-card .branch-info span {
  display: block;
  font-size: 10.5px;
  color: #B8C7DB;
}
.side-meta-note {
  font-size: 10.5px;
  color: #96ACC7;
  text-align: center;
  padding: 0 4px;
  line-height: 1.4;
}

/* SHELL & TOPBAR */
.shell { min-width: 0; padding: 0 28px 48px; }
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 0;
  border-bottom: 1px solid var(--border);
  margin-bottom: 18px;
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
  max-width: 460px;
}
.search-box { position: relative; width: 100%; }
.search-box svg {
  position: absolute; left: 13px; top: 50%; transform: translateY(-50%);
  width: 16px; height: 16px; stroke: var(--muted); fill: none; stroke-width: 2; pointer-events: none;
}
.search-box input {
  width: 100%;
  border: 1px solid var(--border);
  background: var(--surface);
  border-radius: 999px;
  padding: 9px 14px 9px 38px;
  font: inherit;
  font-size: 13px;
  color: var(--ink);
  outline: none;
  box-shadow: var(--shadow-sm);
  transition: all 0.15s ease;
}
.search-box input:focus {
  border-color: var(--navy);
  box-shadow: 0 0 0 3px rgba(31, 58, 95, 0.12);
}

.topbar-right { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.top-date-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  background: var(--surface);
  border: 1px solid var(--border);
  padding: 7px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  color: var(--navy);
  box-shadow: var(--shadow-sm);
}
.top-date-chip svg { width: 14px; height: 14px; stroke: var(--amber-hover); fill: none; stroke-width: 2; }

.btn-icon {
  position: relative;
  background: var(--surface);
  border: 1px solid var(--border);
  width: 38px;
  height: 38px;
  border-radius: 999px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--navy);
  box-shadow: var(--shadow-sm);
  transition: all 0.15s ease;
}
.btn-icon:hover { background: var(--amber-soft); border-color: var(--amber-border); }
.btn-icon svg { width: 17px; height: 17px; stroke: currentColor; fill: none; stroke-width: 2; }
.btn-icon .bell-badge {
  position: absolute; top: -2px; right: -2px; min-width: 17px; height: 17px;
  padding: 0 4px; border-radius: 999px; background: var(--red); color: #fff;
  font-size: 10px; font-weight: 700; display: flex; align-items: center; justify-content: center;
  border: 2px solid #fff;
}

.user-profile-chip {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 4px 12px 4px 4px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}
.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 999px;
  background: var(--navy);
  color: #FFF6E9;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 11.5px;
}
.user-details b { display: block; font-size: 12px; font-weight: 700; color: var(--navy); line-height: 1.2; }
.user-details span { display: block; font-size: 10.5px; color: var(--muted); }

/* FILTER TOOLBAR */
section.filter-toolbar {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 13px 18px;
  margin-bottom: 18px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 18px;
  box-shadow: var(--shadow-sm);
}
.filter-group { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.filter-item { display: flex; align-items: center; gap: 7px; }
.filter-item label.nama {
  font-size: 11px; font-weight: 700; color: var(--muted);
  text-transform: uppercase; letter-spacing: 0.04em;
}
.filter-item input[type=date], .filter-item select {
  border: 1px solid var(--border); border-radius: var(--radius-md);
  padding: 6px 10px; font: inherit; font-size: 12.5px;
  background: #FFF; color: var(--ink); outline: none; cursor: pointer;
}
.filter-item input[type=date]:focus, .filter-item select:focus { border-color: var(--navy); }
.branch-pills { display: flex; gap: 6px; flex-wrap: wrap; }
.branch-pills label {
  display: flex; align-items: center; gap: 6px; background: var(--surface-warm);
  border: 1px solid var(--border); border-radius: 999px;
  padding: 5px 11px; font-size: 12px; cursor: pointer; user-select: none;
  transition: all 0.15s ease;
}
.branch-pills input { accent-color: var(--navy); margin: 0; }
.branch-pills label:has(input:checked) {
  background: #EAF0F7; border-color: var(--navy); color: var(--navy); font-weight: 600;
}
.filter-summary {
  width: 100%;
  font-size: 11.8px;
  color: var(--muted);
  padding-top: 6px;
  border-top: 1px dashed var(--border-light);
}

.btn-secondary {
  border: 1px solid var(--navy); color: var(--navy); background: #FFF;
  border-radius: var(--radius-md); padding: 7px 13px; font: inherit;
  font-size: 12.5px; font-weight: 600; cursor: pointer;
  display: inline-flex; align-items: center; gap: 6px; transition: all 0.15s ease;
}
.btn-secondary:hover { background: #EAF0F7; }
.btn-primary {
  background: var(--amber); border: 1px solid var(--amber); color: #231808;
  border-radius: var(--radius-md); padding: 7px 15px; font: inherit;
  font-size: 12.5px; font-weight: 700; cursor: pointer;
  display: inline-flex; align-items: center; gap: 6px; transition: all 0.15s ease;
}
.btn-primary:hover { background: var(--amber-hover); color: #fff; }

/* HERO BANNER SENJA */
.hero-banner {
  background: linear-gradient(135deg, var(--navy) 0%, #274770 55%, #6A3429 100%);
  border-radius: var(--radius-xl);
  padding: 22px 26px;
  color: #FFF6E9;
  margin-bottom: 18px;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  box-shadow: var(--shadow-md);
}
.hero-banner::after {
  content: "";
  position: absolute; right: -40px; top: -60px; width: 240px; height: 240px;
  border-radius: 999px;
  background: radial-gradient(circle, rgba(224,159,62,0.28) 0%, rgba(224,159,62,0) 70%);
  pointer-events: none;
}
.hero-content { position: relative; z-index: 2; max-width: 720px; }
.hero-banner h2 {
  margin: 0; font-size: 22px; font-weight: 700; color: #FFF6E9; letter-spacing: -0.2px;
}
.hero-banner p { margin: 6px 0 12px; color: #E2E8F0; font-size: 13px; line-height: 1.5; }
.hero-pills { display: flex; gap: 8px; flex-wrap: wrap; }
.hero-pill {
  display: inline-flex; align-items: center; gap: 6px;
  background: rgba(255, 246, 233, 0.13); border: 1px solid rgba(255, 246, 233, 0.22);
  padding: 4px 11px; border-radius: 999px; font-size: 11.5px; color: #FFF6E9;
}
.hero-art {
  width: 74px; height: 74px; border-radius: 18px; background: rgba(255,246,233,0.12);
  border: 1px solid rgba(255,246,233,0.22); display: flex; align-items: center; justify-content: center;
  flex: none; z-index: 2; padding: 8px;
}
.hero-art img { width: 100%; height: 100%; object-fit: contain; }

/* 8 KPI CARDS (4x2 GRID) */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 13px;
  margin-bottom: 20px;
}
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 14px 16px;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 7px;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.kpi-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
.kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.kpi-icon {
  width: 34px; height: 34px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center; flex: none;
}
.kpi-icon svg { width: 18px; height: 18px; stroke-width: 2; fill: none; stroke: currentColor; }
.kpi-icon.navy { background: #EAF0F7; color: var(--navy); }
.kpi-icon.amber { background: var(--amber-soft); color: var(--amber-hover); }
.kpi-icon.green { background: var(--green-bg); color: var(--green); }
.kpi-icon.red { background: var(--red-bg); color: var(--red); }
.kpi-icon.purple { background: var(--purple-bg); color: var(--purple); }
.kpi-label { font-size: 11.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
.kpi-value { font-size: 21px; font-weight: 800; color: var(--navy); letter-spacing: -0.3px; line-height: 1.15; }
.kpi-sub { font-size: 11.5px; color: var(--muted); display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.badge-pill { padding: 2px 7px; border-radius: 999px; font-size: 10.5px; font-weight: 700; }
.badge-pill.up { background: var(--green-bg); color: var(--green); }
.badge-pill.down { background: var(--red-bg); color: var(--red); }
.badge-pill.warn { background: var(--orange-bg); color: var(--orange); }
.badge-pill.info { background: #EAF0F7; color: var(--navy); }

/* GRID & PANELS */
.dashboard-grid { display: grid; grid-template-columns: 1.85fr 1fr; gap: 18px; margin-bottom: 18px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 18px; }
.panel-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 18px 20px;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.panel-head h3 { margin: 0; font-size: 14.5px; font-weight: 700; color: var(--navy); }
.panel-head p { margin: 2px 0 0; font-size: 11.5px; color: var(--muted); }
.chart { width: 100%; min-height: 270px; }

/* INSIGHT LIST */
.insight-list { display: flex; flex-direction: column; gap: 9px; }
.insight {
  border: 1px solid var(--border); border-left: 4px solid var(--navy);
  border-radius: 10px; padding: 10px 12px; background: var(--surface-warm);
}
.insight.danger { border-left-color: var(--red); background: var(--red-bg); }
.insight.warning { border-left-color: var(--amber); background: var(--orange-bg); }
.insight.success { border-left-color: var(--green); background: var(--green-bg); }
.insight .judul { font-weight: 700; color: var(--navy); font-size: 12.5px; }
.insight .isi { font-size: 12px; color: var(--ink-secondary); margin-top: 2px; }
.insight .saran { font-size: 11.5px; color: var(--muted); margin-top: 4px; font-style: italic; }

/* RECENT ORDERS STREAM */
.activity-stream { display: flex; flex-direction: column; gap: 10px; }
.activity-item {
  display: flex; align-items: flex-start; gap: 11px;
  padding-bottom: 9px; border-bottom: 1px solid var(--border-light);
}
.activity-item:last-child { border-bottom: 0; padding-bottom: 0; }
.activity-dot {
  width: 30px; height: 30px; border-radius: 999px;
  display: flex; align-items: center; justify-content: center; flex: none; font-size: 12px; font-weight: 700;
}
.activity-dot.green { background: var(--green-bg); color: var(--green); }
.activity-dot.red { background: var(--red-bg); color: var(--red); }
.activity-dot.amber { background: var(--amber-soft); color: var(--amber-hover); }
.activity-details { flex: 1; min-width: 0; }
.activity-title { font-size: 12.5px; font-weight: 700; color: var(--ink); }
.activity-sub { font-size: 11.5px; color: var(--muted); }
.activity-time { font-size: 11px; color: var(--light-muted); white-space: nowrap; }

/* TABLES & PILLS */
table.data-table { width: 100%; border-collapse: collapse; font-size: 12.3px; }
table.data-table th {
  color: var(--muted); text-align: left; font-size: 10.5px; font-weight: 700;
  text-transform: uppercase; letter-spacing: 0.04em;
  padding: 8px 9px; border-bottom: 1px solid var(--border);
}
table.data-table td { padding: 8px 9px; border-bottom: 1px solid var(--border-light); vertical-align: middle; }
table.data-table tr:hover td { background: var(--surface-warm); }
table.data-table tr:last-child td { border-bottom: 0; }
table.data-table td.num, table.data-table th.num { text-align: right; font-variant-numeric: tabular-nums; }

.status-pill {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 9px; border-radius: 999px; font-size: 11px; font-weight: 700;
}
.status-pill.ready { background: var(--green-bg); color: var(--green); border: 1px solid var(--green-border); }
.status-pill.progress { background: var(--orange-bg); color: var(--orange); border: 1px solid var(--orange-border); }
.status-pill.delayed { background: var(--red-bg); color: var(--red); border: 1px solid var(--red-border); }
.status-pill.cancelled { background: #F1F3F5; color: var(--muted); border: 1px solid #DEE2E6; }

/* FILTER PILLS */
.pill-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
.pill-tab {
  background: var(--surface-warm); border: 1px solid var(--border);
  border-radius: 999px; padding: 5px 12px; font-size: 11.8px; font-weight: 600;
  cursor: pointer; color: var(--ink-secondary); transition: all 0.15s ease;
}
.pill-tab:hover { border-color: var(--navy); color: var(--navy); }
.pill-tab.active { background: var(--navy); border-color: var(--navy); color: #fff; }

/* DENAH MEJA INTERAKTIF (BERBASIS OKUPANSI AKTUAL) */
.floorplan-canvas {
  position: relative; background: #FCF9F2; border: 1px dashed #D6C9B4;
  border-radius: var(--radius-md); padding: 16px; min-height: 360px; overflow: hidden;
}
.zone-box {
  position: absolute; background: #EFE8DA; border: 1px solid #DDD1BC;
  border-radius: var(--radius-sm); display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 700; color: var(--navy);
}
.table-node {
  position: absolute; border-radius: var(--radius-md);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  cursor: pointer; font-weight: 700; font-size: 12px; color: #fff;
  box-shadow: 0 3px 8px rgba(0,0,0,0.12); transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.table-node:hover { transform: scale(1.07); z-index: 10; }
.table-node.selected { outline: 3px solid var(--navy-ink); outline-offset: 2px; z-index: 10; }
.table-node.high { background: var(--maroon); }
.table-node.mid { background: var(--amber); color: #231808; }
.table-node.low { background: var(--green); }
.table-node .sub { font-size: 9.5px; font-weight: 600; opacity: 0.92; }

/* KITCHEN STATION CARDS */
.station-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px; }
.station-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg);
  padding: 14px; box-shadow: var(--shadow-sm); display: flex; flex-direction: column; gap: 8px;
}
.station-card .st-head { display: flex; justify-content: space-between; align-items: center; }
.station-card .st-title { font-weight: 700; color: var(--navy); font-size: 13px; }
.station-card .st-val { font-size: 20px; font-weight: 800; color: var(--ink); }
.station-card .st-sub { font-size: 11.5px; color: var(--muted); }

.ticket-list { display: flex; flex-direction: column; gap: 8px; max-height: 290px; overflow-y: auto; }
.ticket-row {
  background: var(--surface-warm); border: 1px solid var(--border); border-left: 4px solid var(--red);
  border-radius: 10px; padding: 9px 11px; cursor: pointer; transition: background 0.12s;
}
.ticket-row:hover { background: var(--amber-soft); }

/* PROGRESS BAR STOK */
.stock-bar-wrap { width: 90px; height: 7px; background: #EAE4D8; border-radius: 999px; overflow: hidden; display: inline-block; vertical-align: middle; margin-right: 6px; }
.stock-bar-fill { height: 100%; border-radius: 999px; }

/* TAB PAGES */
.halaman { display: none; }
.halaman.aktif { display: block; animation: fadeIn 0.2s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

/* DROPDOWNS */
#search-results-modal {
  display: none; position: absolute; top: 46px; left: 0; width: 100%;
  background: #fff; border: 1px solid var(--border); border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg); z-index: 100; max-height: 360px; overflow-y: auto; padding: 6px 0;
}
.search-result-group {
  padding: 6px 14px; font-size: 10.5px; font-weight: 700; text-transform: uppercase;
  color: var(--muted); letter-spacing: 0.05em;
}
.search-result-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 14px; cursor: pointer; font-size: 12.5px;
}
.search-result-item:hover { background: var(--amber-soft); }

#alerts-dropdown {
  display: none; position: absolute; top: 48px; right: 0; width: 350px;
  background: #fff; border: 1px solid var(--border); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg); z-index: 100; padding: 14px;
}

@media(max-width: 1180px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .dashboard-grid { grid-template-columns: 1fr; }
  .station-grid { grid-template-columns: repeat(2, 1fr); }
}
@media(max-width: 900px) {
  .app { grid-template-columns: 1fr; }
  aside.sidebar { position: static; height: auto; padding: 14px; }
  .side-label, .side-footer { display: none; }
  nav.sidenav { flex-direction: row; overflow-x: auto; gap: 6px; }
  nav.sidenav .tab { white-space: nowrap; width: auto; }
  .shell { padding: 0 14px 28px; }
  .grid2, .station-grid { grid-template-columns: 1fr; }
}
@media print {
  aside.sidebar, .topbar, section.filter-toolbar { display: none !important; }
  .app { display: block; }
  .shell { padding: 0; }
  .halaman { display: block !important; page-break-after: always; }
  .kpi-card, .panel-card { box-shadow: none !important; border: 1px solid #ccc !important; }
}
"""

BODY = """
<div class="app">
<aside class="sidebar">
  <div class="side-brand">
    <img src="__LOGO__" alt="Logo Angkringan Senja" />
    <div class="side-brand-titles">
      <b>Angkringan Senja</b>
      <span>Analitik Operasional</span>
    </div>
  </div>

  <div class="side-label">Halaman Dashboard</div>
  <nav class="sidenav" role="tablist" aria-label="Navigasi halaman">
    <button class="tab active" data-hal="overview">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
        <span>Overview</span>
      </div>
    </button>
    <button class="tab" data-hal="orders">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
        <span>Orders</span>
      </div>
      <span class="tab-badge" id="badge-orders">968</span>
    </button>
    <button class="tab" data-hal="tables">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="9" y1="4" x2="9" y2="20"/></svg>
        <span>Tables</span>
      </div>
      <span class="tab-badge" id="badge-tables">52,9%</span>
    </button>
    <button class="tab" data-hal="kitchen">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        <span>Kitchen</span>
      </div>
      <span class="tab-badge badge-alert" id="badge-late">190</span>
    </button>
    <button class="tab" data-hal="inventory">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>
        <span>Inventory</span>
      </div>
      <span class="tab-badge badge-alert" id="badge-inv">6</span>
    </button>
    <button class="tab" data-hal="sales">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
        <span>Sales</span>
      </div>
    </button>
    <button class="tab" data-hal="profit">
      <div class="tab-main">
        <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><line x1="12" y1="6" x2="12" y2="18"/></svg>
        <span>Profit &amp; Customer</span>
      </div>
      <span class="tab-badge" id="badge-margin">59,2%</span>
    </button>
  </nav>

  <div class="side-footer">
    <div class="side-branch-card">
      <div class="branch-avatar">🏮</div>
      <div class="branch-info">
        <b>Angkringan Senja</b>
        <span>3 Cabang · Kota Padang</span>
      </div>
    </div>
    <div class="side-meta-note">
      <b id="periode-side">1–30 Oktober 2026</b><br/>
      Visualisasi Data · Kerangka CRISP-DM
    </div>
  </div>
</aside>

<main class="shell">
  <!-- TOPBAR -->
  <div class="topbar">
    <div class="topbar-left">
      <div class="search-box">
        <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <input type="text" id="global-search" placeholder="Cari pesanan, menu, meja, atau bahan baku..." autocomplete="off" />
        <div id="search-results-modal"></div>
      </div>
    </div>

    <div class="topbar-right">
      <div class="top-date-chip">
        <svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
        <span id="periode-chip">1–30 Okt 2026</span>
      </div>

      <div style="position:relative">
        <button class="btn-icon" id="btn-bell" type="button" title="Ringkasan Peringatan Otomatis">
          <svg viewBox="0 0 24 24"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
          <span class="bell-badge" id="bell-count">0</span>
        </button>
        <div id="alerts-dropdown">
          <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;padding-bottom:6px;border-bottom:1px solid var(--border)">
            <b style="font-size:13px;color:var(--navy)">Peringatan Berbasis Aturan</b>
            <span style="font-size:11px;color:var(--muted)" id="alerts-subtitle">Filter aktif</span>
          </div>
          <div id="alerts-dropdown-body" style="display:flex;flex-direction:column;gap:8px;font-size:12px"></div>
        </div>
      </div>

      <div class="user-profile-chip">
        <div class="user-avatar">AB</div>
        <div class="user-details">
          <b>Adila Bintang</b>
          <span>Manajer Operasional</span>
        </div>
      </div>
    </div>
  </div>

  <!-- FILTER TOOLBAR -->
  <section class="filter-toolbar" aria-label="Filter data">
    <div class="filter-group">
      <div class="filter-item">
        <label class="nama" for="f-mulai">Mulai</label>
        <input type="date" id="f-mulai" />
      </div>
      <div class="filter-item">
        <label class="nama" for="f-akhir">Sampai</label>
        <input type="date" id="f-akhir" />
      </div>
      <div class="filter-item">
        <label class="nama">Cabang</label>
        <div class="branch-pills" id="f-cabang"></div>
      </div>
      <div class="filter-item">
        <label class="nama" for="f-kanal">Kanal</label>
        <select id="f-kanal">
          <option value="Semua">Semua kanal</option>
          <option value="Dine-in">Dine-in</option>
          <option value="Takeaway">Takeaway</option>
          <option value="Delivery">Delivery</option>
        </select>
      </div>
    </div>

    <div style="display:flex;gap:8px;align-items:center">
      <button class="btn-secondary" id="btn-reset" type="button">Atur Ulang</button>
      <button class="btn-primary" id="btn-print" type="button">Cetak / PDF</button>
    </div>
    <div class="filter-summary" id="filter-aktif"></div>
  </section>

  <!-- 8 KPI UTAMA (SELARAS DENGAN src/metrics.py & facts.json) -->
  <section class="kpi-grid" id="kpi-grid" aria-label="Indikator kinerja utama"></section>

  <!-- PAGE 1: OVERVIEW -->
  <section class="halaman aktif" id="hal-overview" role="tabpanel">
    <div class="hero-banner">
      <div class="hero-content">
        <h2>Ringkasan Operasional Angkringan Senja</h2>
        <p>Pemantauan terpadu kinerja penjualan, kapasitas meja, antrean dapur, stok bahan baku, dan kepuasan pelanggan pada tiga cabang di Kota Padang.</p>
        <div class="hero-pills">
          <div class="hero-pill">Sumber: Data Bersih (Seed 42)</div>
          <div class="hero-pill">3 Cabang: Limau Manis, Khatib Sulaiman, Andalas</div>
          <div class="hero-pill">Target: On-Time &ge;90% · Okupansi 60–85% · Margin &ge;55%</div>
        </div>
      </div>
      <div class="hero-art"><img src="__LOGO__" alt="Angkringan Senja" /></div>
    </div>

    <div class="dashboard-grid">
      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="panel-card">
          <div class="panel-head">
            <div>
              <h3>Tren Revenue Harian (V-01)</h3>
              <p>Garis navy = omzet harian; garis amber putus-putus = rata-rata bergerak 7 hari.</p>
            </div>
          </div>
          <div id="ch-rev" class="chart"></div>
        </div>

        <div class="grid2" style="margin-bottom:0">
          <div class="panel-card">
            <div class="panel-head">
              <div>
                <h3>Revenue per Cabang</h3>
                <p>Kontribusi penjualan tiap cabang pada periode terpilih.</p>
              </div>
            </div>
            <div id="ch-branch" class="chart"></div>
          </div>
          <div class="panel-card">
            <div class="panel-head">
              <div>
                <h3>Komposisi Kanal Penjualan</h3>
                <p>Proporsi revenue Dine-in, Takeaway, dan Delivery.</p>
              </div>
            </div>
            <div id="ch-channel" class="chart"></div>
          </div>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="panel-card">
          <div class="panel-head">
            <div>
              <h3>Insight Otomatis (Aturan Bisnis)</h3>
              <p>Evaluasi ambang batas target dari data terfilter.</p>
            </div>
          </div>
          <div id="insight-list" class="insight-list"></div>
        </div>

        <div class="panel-card">
          <div class="panel-head">
            <div>
              <h3>Pesanan Terbaru pada Filter</h3>
              <p>Lima transaksi terakhir dari dataset aktual.</p>
            </div>
          </div>
          <div id="recent-activity-feed" class="activity-stream"></div>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Kepadatan Pesanan per Hari &amp; Jam</h3>
            <p>Semakin pekat warnanya, semakin padat pesanan pada jam tersebut.</p>
          </div>
        </div>
        <div id="ch-heat" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Menu Terlaris</h3>
            <p>Delapan menu dengan porsi terjual terbanyak.</p>
          </div>
        </div>
        <div id="tbl-menu" style="overflow-x:auto"></div>
      </div>
    </div>
  </section>

  <!-- PAGE 2: ORDERS -->
  <section class="halaman" id="hal-orders" role="tabpanel">
    <div class="dashboard-grid">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Daftar Pesanan Aktual</h3>
            <p>Menampilkan 20 pesanan terbaru sesuai filter aktif.</p>
          </div>
          <div class="pill-tabs" id="order-filter-pills">
            <button class="pill-tab active" data-of="Semua">Semua</button>
            <button class="pill-tab" data-of="Dine-in">Dine-in</button>
            <button class="pill-tab" data-of="Takeaway">Takeaway</button>
            <button class="pill-tab" data-of="Delivery">Delivery</button>
            <button class="pill-tab" data-of="Terlambat">Terlambat (&gt;20m)</button>
            <button class="pill-tab" data-of="Batal">Batal</button>
          </div>
        </div>
        <div style="overflow-x:auto">
          <table class="data-table">
            <thead>
              <tr>
                <th>ID Pesanan</th>
                <th>Tanggal &amp; Jam</th>
                <th>Cabang · Meja/Kanal</th>
                <th>Item Menu</th>
                <th>Status</th>
                <th>Persiapan</th>
                <th class="num">Total</th>
              </tr>
            </thead>
            <tbody id="tbody-orders"></tbody>
          </table>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="panel-card">
          <div class="panel-head">
            <div>
              <h3>Ringkasan Status Pesanan</h3>
              <p>Perbandingan pesanan selesai dan batal.</p>
            </div>
          </div>
          <div id="tbl-status"></div>
        </div>
        <div class="panel-card">
          <div class="panel-head">
            <div>
              <h3>Performa per Kanal</h3>
              <p>AOV dan rata-rata waktu persiapan tiap kanal.</p>
            </div>
          </div>
          <div id="tbl-channel"></div>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Pesanan Masuk per Hari</h3></div>
        <div id="ch-orders-day" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Metode Pembayaran</h3></div>
        <div id="ch-pay" class="chart"></div>
      </div>
    </div>
    <div class="panel-card">
      <div class="panel-head"><h3>Distribusi Pesanan menurut Jam</h3></div>
      <div id="ch-hour" class="chart"></div>
    </div>
  </section>

  <!-- PAGE 3: TABLES -->
  <section class="halaman" id="hal-tables" role="tabpanel">
    <div class="dashboard-grid">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Peta Utilisasi Meja per Cabang</h3>
            <p>Warna dihitung dari persentase hari meja terpakai pada periode terpilih. Klik meja untuk rincian aktual.</p>
          </div>
          <div class="pill-tabs" id="branch-floor-tabs"></div>
        </div>
        <div style="display:flex;gap:14px;font-size:11.5px;color:var(--muted);margin-bottom:10px;flex-wrap:wrap">
          <span><b style="color:var(--maroon)">●</b> Utilisasi Tinggi (&ge;60%)</span>
          <span><b style="color:var(--amber-hover)">●</b> Utilisasi Sedang (40–59%)</span>
          <span><b style="color:var(--green)">●</b> Utilisasi Rendah (&lt;40%)</span>
        </div>
        <div class="floorplan-canvas">
          <div class="zone-box" style="top:12px;left:12px;width:130px;height:64px">Dapur &amp; Bakaran</div>
          <div class="zone-box" style="top:12px;right:12px;width:155px;height:52px">Bar Wedang &amp; Kasir</div>
          <div class="zone-box" style="bottom:10px;left:50%;transform:translateX(-50%);padding:4px 16px;border-radius:999px">Pintu Masuk</div>
          <div id="interactive-tables-layer"></div>
        </div>
      </div>

      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3 id="drawer-table-title">Rincian Meja</h3>
            <p>Statistik dine-in aktual meja terpilih</p>
          </div>
          <span class="status-pill ready" id="drawer-table-status">Pilih Meja</span>
        </div>
        <div id="drawer-table-body" style="font-size:12.5px;color:var(--ink-secondary)">
          Klik salah satu meja pada peta di sebelah kiri untuk melihat jumlah pesanan, total tamu, total revenue, serta lima transaksi terakhirnya.
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Meja Paling Sering Terpakai</h3></div>
        <div id="ch-table-util" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Okupansi per Cabang</h3></div>
        <div id="ch-branch-occ" class="chart"></div>
      </div>
    </div>
    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Okupansi menurut Tipe Meja</h3></div>
        <div id="ch-table-type" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>10 Meja dengan Utilisasi Tertinggi</h3></div>
        <div id="tbl-table" style="overflow-x:auto"></div>
      </div>
    </div>
  </section>

  <!-- PAGE 4: KITCHEN -->
  <section class="halaman" id="hal-kitchen" role="tabpanel">
    <div class="station-grid" id="kitchen-station-grid"></div>

    <div class="dashboard-grid">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Distribusi Waktu Persiapan (Batas 20 Menit)</h3>
            <p>Garis merah putus-putus menandai batas keterlambatan kebijakan manajemen.</p>
          </div>
        </div>
        <div id="ch-prep" class="chart"></div>
      </div>

      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Pesanan Melebihi Batas 20 Menit</h3>
            <p>Daftar pesanan terlambat terparah pada filter aktif.</p>
          </div>
        </div>
        <div id="kitchen-late-list" class="ticket-list"></div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Sebaran Waktu Persiapan per Cabang (Box Plot)</h3></div>
        <div id="ch-prep-box" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Keterlambatan per Jam</h3></div>
        <div id="ch-late-hour" class="chart"></div>
      </div>
    </div>
  </section>

  <!-- PAGE 5: INVENTORY -->
  <section class="halaman" id="hal-inventory" role="tabpanel">
    <div class="dashboard-grid">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Daftar Stok Bahan Baku</h3>
            <p>Perbandingan stok saat ini terhadap batas minimum tiap cabang.</p>
          </div>
          <div class="pill-tabs" id="inv-filter-pills">
            <button class="pill-tab active" data-if="Semua">Semua</button>
            <button class="pill-tab" data-if="Kritis">Kritis</button>
            <button class="pill-tab" data-if="Menipis">Menipis</button>
            <button class="pill-tab" data-if="Aman">Aman</button>
          </div>
        </div>
        <div style="overflow-x:auto">
          <table class="data-table">
            <thead>
              <tr>
                <th>Bahan Baku</th>
                <th>Cabang</th>
                <th>Stok / Minimum</th>
                <th>Rasio Aman</th>
                <th>Status</th>
                <th class="num">Nilai Stok</th>
              </tr>
            </thead>
            <tbody id="tbody-inventory"></tbody>
          </table>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="panel-card">
          <div class="panel-head"><h3>Komposisi Status Stok</h3></div>
          <div id="ch-inv-donut" class="chart" style="min-height:240px"></div>
        </div>
        <div class="panel-card">
          <div class="panel-head"><h3>Nilai Stok per Cabang</h3></div>
          <div id="ch-inv-branch" class="chart" style="min-height:240px"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- PAGE 6: SALES -->
  <section class="halaman" id="hal-sales" role="tabpanel">
    <div class="dashboard-grid">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Tren Penjualan &amp; Moving Average</h3>
            <p>Perkembangan omzet harian pada rentang tanggal terpilih.</p>
          </div>
        </div>
        <div id="ch-sales-trend" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Proporsi Kategori Menu</h3></div>
        <div id="ch-cat-share" class="chart"></div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>10 Menu dengan Revenue Tertinggi</h3></div>
        <div id="ch-top-menu-bar" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Tren Pesanan Harian menurut Kanal</h3></div>
        <div id="ch-orders-channel-trend" class="chart"></div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Peringkat Revenue Cabang</h3></div>
        <div id="ch-branch-rank" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Pesanan menurut Kelompok Diskon</h3></div>
        <div id="ch-discount" class="chart"></div>
      </div>
    </div>
  </section>

  <!-- PAGE 7: PROFIT & CUSTOMER -->
  <section class="halaman" id="hal-profit" role="tabpanel">
    <div class="dashboard-grid">
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Revenue vs Food Cost Harian</h3>
            <p>Perbandingan omzet penjualan dan biaya bahan baku harian.</p>
          </div>
        </div>
        <div id="ch-sales-vs-cost" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Komposisi Biaya &amp; Laba Kotor</h3>
            <p>Proporsi biaya bahan terhadap margin kotor.</p>
          </div>
        </div>
        <div id="ch-cost-donut" class="chart"></div>
      </div>
    </div>

    <div class="panel-card" style="margin-bottom:18px">
      <div class="panel-head">
        <div>
          <h3>Profitabilitas Seluruh Menu (22 Item)</h3>
          <p>Evaluasi harga jual, food cost, laba kotor, serta margin tiap menu terhadap target &ge; 55%.</p>
        </div>
      </div>
      <div style="overflow-x:auto">
        <table class="data-table">
          <thead>
            <tr>
              <th>Nama Menu</th>
              <th>Kategori</th>
              <th class="num">Terjual</th>
              <th class="num">Harga Jual</th>
              <th class="num">Food Cost</th>
              <th class="num">Margin %</th>
              <th>Status Target</th>
            </tr>
          </thead>
          <tbody id="tbody-menu-profit"></tbody>
        </table>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Laba Kotor per Cabang</h3></div>
        <div id="ch-profit-branch" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Margin Kotor per Cabang</h3></div>
        <div id="ch-margin-branch" class="chart"></div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Distribusi Rating Pelanggan</h3></div>
        <div id="ch-rating-dist" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head"><h3>Rata-rata Rating per Cabang</h3></div>
        <div id="ch-rating-branch" class="chart"></div>
      </div>
    </div>

    <div class="grid2">
      <div class="panel-card">
        <div class="panel-head"><h3>Kata Paling Sering Muncul pada Ulasan</h3></div>
        <div id="ch-words" class="chart"></div>
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <h3>Ulasan Pelanggan Rating 1–3 Bintang</h3>
            <p>Masukan spesifik untuk perbaikan kualitas layanan &amp; waktu tunggu.</p>
          </div>
        </div>
        <div id="customer-reviews-box" style="display:flex;flex-direction:column;gap:8px;max-height:280px;overflow-y:auto"></div>
      </div>
    </div>
  </section>
</main>
</div>
"""

APP_JS = r"""
(function () {
  "use strict";
  const D = DATA;
  const PAL = {
    navy: "#1F3A5F", amber: "#E09F3E", maroon: "#9E2A2B", green: "#2A9D8F",
    yellow: "#E9C46A", red: "#C1121F", purple: "#6D597A", muted: "#6C757D", line: "#EDE7DB"
  };
  const CH_COLORS = { "Dine-in": PAL.navy, "Takeaway": PAL.amber, "Delivery": PAL.maroon };
  const CAT_COLORS = { "Makanan": PAL.navy, "Minuman": PAL.amber, "Sate": PAL.maroon, "Camilan": PAL.green, "Gorengan & Lauk": PAL.purple };
  const DOW = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"];
  const BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
  const STOP = new Set(("yang dan di ke dari untuk dengan ini itu saya kami sudah tidak ada sangat juga atau tapi karena saat ketika pada akan masih hanya lebih bisa agar oleh dalam adalah nya banget aja gak nggak udah para suatu sebagai jika maka namun tetapi cukup sedikit beberapa datang area perlu dibersihkan menu makanan minuman rasanya agak penyajian porsi porsinya banyak pilihan harga tempat").split(" "));

  const BRANCH = Object.fromEntries(D.branches.map(b => [b[0], b[1]]));
  const MENUS = Object.fromEntries(D.menus.map(m => [m[0], {
    id: m[0], name: m[1], cat: m[2], price: m[3], cost: m[4], profit: m[5], margin: m[6]
  }]));
  const ORDERS = D.orders.map(r => ({
    id: r[0], date: r[1], branch: r[2], channel: r[3], pay: r[4],
    status: r[5], total: r[6], prep: r[7], table: r[8], staff: r[9],
    cust: r[10], disc: r[11], hour: r[12], dow: r[13], discPct: r[14], dt: r[15]
  }));
  const ITEMS = D.items.map(r => ({ oid: r[0], mid: r[1], qty: r[2], total: r[3], cost: r[4] }));
  const ITEMS_BY_OID = {};
  ITEMS.forEach(i => { (ITEMS_BY_OID[i.oid] = ITEMS_BY_OID[i.oid] || []).push(i); });
  const ORDER_BRANCH = {};
  const ORDER_DATE = {};
  ORDERS.forEach(o => { ORDER_BRANCH[o.id] = o.branch; ORDER_DATE[o.id] = o.date; });

  const FEED = D.feedback.map(r => ({ oid: r[0], rating: r[1], text: r[2] }));
  const INV = D.inventory.map(r => ({
    branch: r[0], id: r[1], name: r[2], unit: r[3], stock: r[4], min: r[5],
    cost: r[6], status: r[7], val: r[4] * r[6]
  }));
  const TABLES = D.tables.map(r => ({ id: r[0], branch: r[1], type: r[2], seats: r[3], status: r[4] }));

  const state = {
    start: D.period[0],
    end: D.period[1],
    branches: new Set(D.branches.map(b => b[0])),
    channel: "Semua",
    orderFilter: "Semua",
    invFilter: "Semua",
    selectedFloorBranch: D.branches[0][0],
    selectedTable: null
  };

  const nf = new Intl.NumberFormat("id-ID");
  const fmt = n => nf.format(Math.round(Number(n) || 0));
  const rp = n => "Rp " + fmt(n);
  const des = (n, d = 1) => Number(n || 0).toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d });
  const pct = (n, d = 1) => des(n, d) + "%";
  const sum = (arr, f) => arr.reduce((a, x) => a + f(x), 0);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const tgl = iso => { const p = String(iso).split("-"); return (+p[2]) + " " + BULAN[+p[1] - 1]; };

  function inFilter(o) {
    return o.date >= state.start && o.date <= state.end &&
      state.branches.has(o.branch) && (state.channel === "Semua" || o.channel === state.channel);
  }

  function extractWords(list, n) {
    const m = {};
    list.forEach(f => {
      const t = (f.text || "").toLowerCase().match(/[a-z]+/g) || [];
      t.forEach(w => { if (w.length > 2 && !STOP.has(w)) m[w] = (m[w] || 0) + 1; });
    });
    return Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, n || 15);
  }

  function build() {
    const os = ORDERS.filter(inFilter);
    const ids = new Set(os.map(o => o.id));
    const done = os.filter(o => o.status === "Selesai");
    const doneIds = new Set(done.map(o => o.id));
    const its = ITEMS.filter(i => ids.has(i.oid) && doneIds.has(i.oid));
    const fb = FEED.filter(f => doneIds.has(f.oid));
    const dates = Array.from(new Set(os.map(o => o.date))).sort();
    const nDays = Math.max(1, dates.length);

    const revenue = sum(done, o => o.total);
    const cost = sum(its, i => i.cost);
    const gross = revenue - cost;
    const margin = revenue ? gross / revenue * 100 : 0;
    const aov = done.length ? revenue / done.length : 0;
    const lateOrders = done.filter(o => o.prep > 20);
    const late = lateOrders.length;
    const avgPrep = done.length ? sum(done, o => o.prep) / done.length : 0;
    const ontime = done.length ? (done.length - late) / done.length * 100 : 0;
    const dine = done.filter(o => o.channel === "Dine-in");

    const activeTables = TABLES.filter(t => state.branches.has(t.branch));
    const tableDays = new Set(dine.map(o => o.date + "|" + o.table)).size;
    const occ = tableDays / Math.max(1, activeTables.length * nDays) * 100;
    const rating = fb.length ? sum(fb, f => f.rating) / fb.length : 0;
    const positive = fb.length ? fb.filter(f => f.rating >= 4).length / fb.length * 100 : 0;

    const inv = INV.filter(r => state.branches.has(r.branch));
    const invVal = sum(inv, r => r.val);
    const invCrit = inv.filter(r => r.status === "Kritis");
    const invLow = inv.filter(r => r.status === "Menipis");
    const invAlertVal = sum(inv.filter(r => r.status !== "Aman"), r => r.val);
    const invAlertPct = invVal ? invAlertVal / invVal * 100 : 0;

    const daily = {}, branch = {}, channel = {}, pay = {}, hour = {}, cat = {}, menuSold = {};
    const heat = Array.from({ length: 7 }, () => ({}));
    const hoursSet = new Set();

    done.forEach(o => {
      daily[o.date] = daily[o.date] || { orders: 0, revenue: 0, cost: 0, Dine: 0, Takeaway: 0, Delivery: 0 };
      daily[o.date].orders++;
      daily[o.date].revenue += o.total;
      if (o.channel === "Dine-in") daily[o.date].Dine++;
      else if (o.channel === "Takeaway") daily[o.date].Takeaway++;
      else daily[o.date].Delivery++;

      branch[o.branch] = branch[o.branch] || { orders: 0, revenue: 0, cost: 0, late: 0 };
      branch[o.branch].orders++;
      branch[o.branch].revenue += o.total;
      if (o.prep > 20) branch[o.branch].late++;

      channel[o.channel] = (channel[o.channel] || 0) + o.total;
      pay[o.pay] = (pay[o.pay] || 0) + o.total;
      hour[o.hour] = hour[o.hour] || { orders: 0, late: 0 };
      hour[o.hour].orders++;
      if (o.prep > 20) hour[o.hour].late++;
      heat[o.dow][o.hour] = (heat[o.dow][o.hour] || 0) + 1;
      hoursSet.add(o.hour);
    });

    its.forEach(i => {
      const m = MENUS[i.mid];
      if (!m) return;
      const dt = ORDER_DATE[i.oid];
      if (dt && daily[dt]) daily[dt].cost += i.cost;
      const br = ORDER_BRANCH[i.oid];
      if (br && branch[br]) branch[br].cost += i.cost;
      const row = menuSold[i.mid] || (menuSold[i.mid] = { id: i.mid, name: m.name, cat: m.cat, price: m.price, costUnit: m.cost, qty: 0, rev: 0, cost: 0 });
      row.qty += i.qty;
      row.rev += i.total;
      row.cost += i.cost;
      cat[m.cat] = (cat[m.cat] || 0) + i.total;
    });

    const hours = Array.from(hoursSet).sort((a, b) => a - b);
    const tableUse = {};
    const tableStats = {};
    dine.forEach(o => {
      if (!o.table) return;
      (tableUse[o.table] = tableUse[o.table] || new Set()).add(o.date);
      const st = tableStats[o.table] || (tableStats[o.table] = { orders: 0, rev: 0, guests: 0, list: [] });
      st.orders++;
      st.rev += o.total;
      st.guests += o.cust;
      st.list.push(o);
    });
    const tableRows = activeTables.map(t => ({
      id: t.id, branch: t.branch, type: t.type, seats: t.seats,
      days: tableUse[t.id] ? tableUse[t.id].size : 0,
      util: (tableUse[t.id] ? tableUse[t.id].size : 0) / nDays * 100,
      stats: tableStats[t.id] || { orders: 0, rev: 0, guests: 0, list: [] }
    })).sort((a, b) => b.util - a.util || a.id.localeCompare(b.id));

    const branchRating = {};
    done.forEach(o => {
      fb.filter(f => f.oid === o.id).forEach(f => {
        const b = branchRating[o.branch] || (branchRating[o.branch] = { sum: 0, n: 0 });
        b.sum += f.rating;
        b.n++;
      });
    });

    const peakHour = hours.reduce((best, h) => (hour[h].orders > (hour[best] ? hour[best].orders : -1) ? h : best), hours[0]);

    // Rule-based Insights (selaras dengan metrics.py)
    const insights = [];
    if (ontime < 90) {
      insights.push({
        tone: "danger",
        judul: `Keterlambatan dapur ${pct(100 - ontime)} (${fmt(late)} pesanan > 20 mnt)`,
        isi: `Rata-rata waktu persiapan ${des(avgPrep)} menit (target <= 15 menit), puncak antrean terjadi sekitar pukul ${peakHour != null ? peakHour : 19}:00.`,
        saran: "Tambah fokus juru masak di stasiun bakaran/sate pada jam 19:00–21:00."
      });
    }
    if (occ < 60) {
      insights.push({
        tone: "warning",
        judul: `Okupansi meja ${pct(occ)} di bawah target 60–85%`,
        isi: `Hanya ${fmt(tableDays)} meja-hari terisi dari kapasitas ${fmt(activeTables.length * nDays)} meja-hari.`,
        saran: "Optimalkan promosi dine-in awal sore (16:00–18:00) dan tata ulang kapasitas lesehan."
      });
    }
    if (invCrit.length > 0 || invLow.length > 0) {
      insights.push({
        tone: invCrit.length ? "danger" : "warning",
        judul: `${invCrit.length} stok kritis & ${invLow.length} stok menipis`,
        isi: `Nilai stok berisiko mencapai ${rp(invAlertVal)} (${pct(invAlertPct)} dari total nilai stok).`,
        saran: `Segera restock: ${invCrit.concat(invLow).slice(0, 4).map(x => x.name).join(", ")}.`
      });
    }
    if (margin >= 55) {
      insights.push({
        tone: "success",
        judul: `Margin kotor sehat sebesar ${pct(margin)} (target >= 55%)`,
        isi: `Laba kotor mencapai ${rp(gross)} dari total revenue ${rp(revenue)}.`,
        saran: "Pertahankan porsi penjualan minuman hangat & sate bermargin tinggi."
      });
    } else {
      insights.push({
        tone: "warning",
        judul: `Margin kotor ${pct(margin)} di bawah target 55%`,
        isi: `Biaya bahan mencapai ${rp(cost)}.`,
        saran: "Evaluasi menu bermargin < 55% seperti Nasi Bakar Ayam & Sate Telur Puyuh."
      });
    }
    if (rating < 4.2) {
      insights.push({
        tone: "warning",
        judul: `Rata-rata rating ${des(rating, 2)}/5 dari ${fmt(fb.length)} ulasan`,
        isi: `Sebagian ulasan 1–3 bintang menyoroti waktu tunggu pada jam ramai.`,
        saran: "Percepat penyajian pesanan dine-in agar kepuasan naik >= 4,3/5."
      });
    }

    return {
      os, done, its, fb, dates, nDays, revenue, cost, gross, margin, aov,
      late, lateOrders, avgPrep, ontime, tableDays, activeTables, occ,
      rating, positive, inv, invVal, invCrit, invLow, invAlertVal, invAlertPct,
      daily, branch, channel, pay, hour, hours, heat, cat, menuSold,
      tableRows, branchRating, peakHour, words: extractWords(fb, 15), insights
    };
  }

  function plot(id, traces, layout) {
    const el = document.getElementById(id);
    if (!el || typeof Plotly === "undefined") return;
    const base = {
      margin: { l: 48, r: 18, t: 22, b: 38 },
      paper_bgcolor: "#FFFFFF",
      plot_bgcolor: "#FFFFFF",
      font: { family: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif", size: 11.5, color: "#4A525D" },
      xaxis: { gridcolor: PAL.line, zeroline: false },
      yaxis: { gridcolor: PAL.line, zeroline: false },
      hoverlabel: { bgcolor: PAL.navy, font: { color: "#FFFFFF", size: 12 } },
      showlegend: false,
      ...layout
    };
    Plotly.react(el, traces, base, { displayModeBar: false, responsive: true });
  }

  function renderKPI(A) {
    const el = document.getElementById("kpi-grid");
    if (!el) return;
    el.innerHTML = `
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Total Revenue</span><div class="kpi-icon navy"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/></svg></div></div>
        <div class="kpi-value">${rp(A.revenue)}</div>
        <div class="kpi-sub"><span class="badge-pill info">AOV ${rp(A.aov)}</span> dari ${fmt(A.done.length)} selesai</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Pesanan Selesai</span><div class="kpi-icon green"><svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/></svg></div></div>
        <div class="kpi-value">${fmt(A.done.length)}</div>
        <div class="kpi-sub"><span class="badge-pill ${A.os.length - A.done.length > 0 ? "warn" : "up"}">${fmt(A.os.length - A.done.length)} Batal</span> dari ${fmt(A.os.length)} masuk</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Margin Kotor</span><div class="kpi-icon amber"><svg viewBox="0 0 24 24"><line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg></div></div>
        <div class="kpi-value">${pct(A.margin)}</div>
        <div class="kpi-sub"><span class="badge-pill ${A.margin >= 55 ? "up" : "down"}">Target &ge; 55%</span> Laba ${rp(A.gross)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Rata-rata Persiapan</span><div class="kpi-icon navy"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg></div></div>
        <div class="kpi-value">${des(A.avgPrep)} mnt</div>
        <div class="kpi-sub"><span class="badge-pill ${A.avgPrep <= 15 ? "up" : "warn"}">Target &le; 15 mnt</span> jam puncak ${A.peakHour != null ? A.peakHour : 19}:00</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Pesanan Tepat Waktu</span><div class="kpi-icon red"><svg viewBox="0 0 24 24"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/></svg></div></div>
        <div class="kpi-value">${pct(A.ontime)}</div>
        <div class="kpi-sub"><span class="badge-pill ${A.ontime >= 90 ? "up" : "down"}">${fmt(A.late)} terlambat</span> batas &le; 20 mnt</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Okupansi Meja</span><div class="kpi-icon purple"><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/></svg></div></div>
        <div class="kpi-value">${pct(A.occ)}</div>
        <div class="kpi-sub"><span class="badge-pill ${A.occ >= 60 ? "up" : "warn"}">Target 60–85%</span> ${fmt(A.tableDays)} meja-hari</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Rating Pelanggan</span><div class="kpi-icon amber"><svg viewBox="0 0 24 24"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg></div></div>
        <div class="kpi-value">${des(A.rating, 2)} / 5</div>
        <div class="kpi-sub"><span class="badge-pill up">${pct(A.positive)} positif</span> ${fmt(A.fb.length)} ulasan</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top"><span class="kpi-label">Stok Berisiko</span><div class="kpi-icon red"><svg viewBox="0 0 24 24"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg></div></div>
        <div class="kpi-value">${rp(A.invAlertVal)}</div>
        <div class="kpi-sub"><span class="badge-pill ${A.invCrit.length ? "down" : "up"}">${A.invCrit.length} kritis · ${A.invLow.length} menipis</span> (${pct(A.invAlertPct)})</div>
      </div>
    `;

    // Sync sidebar & bell badges dynamically from actual filtered data
    const bOrd = document.getElementById("badge-orders"); if (bOrd) bOrd.textContent = fmt(A.done.length);
    const bTbl = document.getElementById("badge-tables"); if (bTbl) bTbl.textContent = pct(A.occ);
    const bLate = document.getElementById("badge-late"); if (bLate) bLate.textContent = fmt(A.late);
    const bInv = document.getElementById("badge-inv"); if (bInv) bInv.textContent = fmt(A.invCrit.length + A.invLow.length);
    const bMar = document.getElementById("badge-margin"); if (bMar) bMar.textContent = pct(A.margin);

    const bellCnt = document.getElementById("bell-count");
    const alertsBody = document.getElementById("alerts-dropdown-body");
    const alerts = A.insights.filter(i => i.tone !== "success");
    if (bellCnt) bellCnt.textContent = alerts.length;
    if (alertsBody) {
      alertsBody.innerHTML = alerts.length
        ? alerts.map(a => `<div class="insight ${a.tone}" style="padding:8px 10px"><div class="judul">${esc(a.judul)}</div><div class="isi">${esc(a.isi)}</div></div>`).join("")
        : '<div class="insight success"><div class="judul">Semua metrik dalam target</div></div>';
    }
  }

  function renderOverview(A) {
    const dates = Object.keys(A.daily).sort();
    const rev = dates.map(d => A.daily[d].revenue);
    const avg = rev.map((_, i) => {
      const part = rev.slice(Math.max(0, i - 6), i + 1);
      return sum(part, x => x) / part.length;
    });
    plot("ch-rev", [
      { x: dates, y: rev, type: "scatter", mode: "lines+markers", name: "Revenue harian",
        line: { color: PAL.navy, width: 2.4 }, marker: { size: 5 }, fill: "tozeroy", fillcolor: "rgba(31,58,95,0.06)" },
      { x: dates, y: avg, type: "scatter", mode: "lines", name: "Rata-rata 7 hari",
        line: { color: PAL.amber, width: 2.2, dash: "dash" } }
    ], { showlegend: true, legend: { orientation: "h", y: 1.14, x: 0 }, yaxis: { tickformat: ",d" } });

    const br = Object.keys(A.branch).map(id => ({ id, ...A.branch[id] })).sort((a, b) => a.revenue - b.revenue);
    plot("ch-branch", [{
      x: br.map(b => b.revenue), y: br.map(b => BRANCH[b.id] || b.id), type: "bar", orientation: "h",
      marker: { color: [PAL.navy, PAL.amber, PAL.maroon].slice(0, br.length) },
      text: br.map(b => rp(b.revenue)), textposition: "auto"
    }], { margin: { l: 120, r: 18, t: 20, b: 36 }, xaxis: { tickformat: ",d" } });

    const ch = Object.entries(A.channel).sort((a, b) => b[1] - a[1]);
    plot("ch-channel", [{
      labels: ch.map(c => c[0]), values: ch.map(c => c[1]), type: "pie", hole: 0.48,
      marker: { colors: ch.map(c => CH_COLORS[c[0]] || PAL.navy) }, textinfo: "label+percent"
    }], { margin: { l: 15, r: 15, t: 20, b: 20 } });

    const z = DOW.map((_, i) => A.hours.map(h => A.heat[i][h] || 0));
    plot("ch-heat", [{
      z, x: A.hours.map(h => h + ":00"), y: DOW, type: "heatmap", colorscale: "YlOrBr",
      text: z, texttemplate: "%{text}", textfont: { size: 10 }, showscale: false
    }], { margin: { l: 68, r: 18, t: 20, b: 38 } });

    const top = Object.values(A.menuSold).sort((a, b) => b.qty - a.qty).slice(0, 8);
    document.getElementById("tbl-menu").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Menu</th><th>Kategori</th><th class="num">Porsi</th><th class="num">Revenue</th></tr></thead>
        <tbody>${top.map(m => `<tr><td><b>${esc(m.name)}</b></td><td>${esc(m.cat)}</td><td class="num">${fmt(m.qty)}</td><td class="num">${rp(m.rev)}</td></tr>`).join("")}</tbody>
      </table>`;

    document.getElementById("insight-list").innerHTML = A.insights.map(i =>
      `<div class="insight ${i.tone}"><div class="judul">${esc(i.judul)}</div><div class="isi">${esc(i.isi)}</div><div class="saran">Saran: ${esc(i.saran)}</div></div>`
    ).join("");

    // 5 pesanan aktual terbaru pada filter
    const latest = A.done.slice(-5).reverse();
    document.getElementById("recent-activity-feed").innerHTML = latest.length ? latest.map(o => {
      const items = (ITEMS_BY_OID[o.id] || []).map(i => `${(MENUS[i.mid] || {}).name || i.mid} x${i.qty}`).join(", ");
      const isLate = o.prep > 20;
      return `
        <div class="activity-item">
          <div class="activity-dot ${isLate ? "red" : "green"}">${isLate ? "!" : "✓"}</div>
          <div class="activity-details">
            <div class="activity-title">#${esc(o.id)} · ${esc(BRANCH[o.branch] || o.branch)} (${esc(o.table || o.channel)})</div>
            <div class="activity-sub">${esc(items || "Pesanan")} · ${rp(o.total)}</div>
          </div>
          <div class="activity-time">${tgl(o.date)} · ${des(o.prep, 0)}m</div>
        </div>`;
    }).join("") : '<p style="color:var(--muted)">Tidak ada transaksi pada filter ini.</p>';
  }

  function renderOrdersTable(A) {
    let rows = state.orderFilter === "Semua" ? A.os
      : state.orderFilter === "Terlambat" ? A.done.filter(o => o.prep > 20)
      : state.orderFilter === "Batal" ? A.os.filter(o => o.status === "Batal")
      : A.os.filter(o => o.channel === state.orderFilter);
    rows = rows.slice(-20).reverse();

    document.getElementById("tbody-orders").innerHTML = rows.length ? rows.map(o => {
      const itemsText = (ITEMS_BY_OID[o.id] || []).map(i => `${(MENUS[i.mid] || {}).name || i.mid} (x${i.qty})`).join(", ");
      const stCls = o.status === "Batal" ? "cancelled" : (o.prep > 20 ? "delayed" : "ready");
      const stTxt = o.status === "Batal" ? "Batal" : (o.prep > 20 ? "Terlambat" : "Selesai");
      return `
        <tr>
          <td><b>#${esc(o.id)}</b></td>
          <td>${tgl(o.date)} · ${String(o.hour).padStart(2, "0")}:00</td>
          <td>${esc(BRANCH[o.branch])} · ${esc(o.table || o.channel)}</td>
          <td style="max-width:230px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${esc(itemsText)}">${esc(itemsText)}</td>
          <td><span class="status-pill ${stCls}">${stTxt}</span></td>
          <td>${o.status === "Batal" ? "—" : des(o.prep, 0) + " mnt"}</td>
          <td class="num">${rp(o.total)}</td>
        </tr>`;
    }).join("") : '<tr><td colspan="7" style="text-align:center;color:var(--muted)">Tidak ada pesanan pada kategori ini.</td></tr>';
  }

  function renderOrders(A) {
    renderOrdersTable(A);

    const st = {};
    A.os.forEach(o => { st[o.status] = (st[o.status] || 0) + 1; });
    document.getElementById("tbl-status").innerHTML = `
      <table class="data-table"><thead><tr><th>Status</th><th class="num">Pesanan</th><th class="num">Porsi</th></tr></thead>
      <tbody>${Object.entries(st).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num">${fmt(v)}</td><td class="num">${pct(v / Math.max(1, A.os.length) * 100)}</td></tr>`).join("")}</tbody></table>`;

    const chs = Object.entries(A.channel).sort((a, b) => b[1] - a[1]);
    document.getElementById("tbl-channel").innerHTML = `
      <table class="data-table"><thead><tr><th>Kanal</th><th class="num">Pesanan</th><th class="num">AOV</th><th class="num">Persiapan</th></tr></thead>
      <tbody>${chs.map(([c, rev]) => {
        const sub = A.done.filter(o => o.channel === c);
        return `<tr><td>${esc(c)}</td><td class="num">${fmt(sub.length)}</td><td class="num">${rp(sub.length ? rev / sub.length : 0)}</td><td class="num">${des(sub.length ? sum(sub, x => x.prep) / sub.length : 0)} mnt</td></tr>`;
      }).join("")}</tbody></table>`;

    const dates = Object.keys(A.daily).sort();
    plot("ch-orders-day", [{ x: dates, y: dates.map(d => A.daily[d].orders), type: "bar", marker: { color: PAL.navy } }], { yaxis: { tickformat: ",d" } });

    const pay = Object.entries(A.pay).sort((a, b) => b[1] - a[1]);
    plot("ch-pay", [{
      labels: pay.map(p => p[0]), values: pay.map(p => p[1]), type: "pie", hole: 0.48,
      marker: { colors: [PAL.navy, PAL.amber, PAL.maroon, PAL.green] }, textinfo: "label+percent"
    }], { margin: { l: 15, r: 15, t: 20, b: 20 } });

    plot("ch-hour", [{
      x: A.hours.map(h => h + ":00"), y: A.hours.map(h => A.hour[h] ? A.hour[h].orders : 0),
      type: "bar", marker: { color: PAL.amber }
    }], { yaxis: { tickformat: ",d" } });
  }

  window.selectFloorBranch = function (bid) {
    state.selectedFloorBranch = bid;
    renderTables(curA);
  };

  window.selectFloorTable = function (tid) {
    state.selectedTable = tid;
    const row = curA.tableRows.find(t => t.id === tid);
    if (row) {
      document.getElementById("drawer-table-title").textContent = `Meja ${row.id} (${BRANCH[row.branch]})`;
      const stEl = document.getElementById("drawer-table-status");
      stEl.textContent = pct(row.util) + " Utilisasi";
      stEl.className = "status-pill " + (row.util >= 60 ? "delayed" : (row.util >= 40 ? "progress" : "ready"));

      const recent = row.stats.list.slice(-5).reverse();
      document.getElementById("drawer-table-body").innerHTML = `
        <div style="background:var(--surface-warm);padding:10px 12px;border-radius:10px;border:1px solid var(--border);margin-bottom:12px">
          <div><b>Tipe:</b> ${esc(row.type)} · ${row.seats} Kursi</div>
          <div><b>Hari Terpakai:</b> ${row.days} dari ${curA.nDays} hari (${pct(row.util)})</div>
          <div><b>Total Pesanan Dine-in:</b> ${fmt(row.stats.orders)} pesanan (${fmt(row.stats.guests)} tamu)</div>
          <div><b>Total Revenue Meja:</b> ${rp(row.stats.rev)}</div>
        </div>
        <b style="display:block;margin-bottom:6px;color:var(--navy)">5 Transaksi Terakhir di Meja Ini:</b>
        ${recent.length ? recent.map(o => `
          <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border-light)">
            <span>#${esc(o.id)} · ${tgl(o.date)} (${o.cust} tamu)</span>
            <b>${rp(o.total)}</b>
          </div>
        `).join("") : '<span style="color:var(--muted)">Belum ada transaksi dine-in pada filter ini.</span>'}
      `;
    }
    renderTables(curA);
  };

  function renderTables(A) {
    const activeBranches = D.branches.filter(b => state.branches.has(b[0]));
    if (!state.branches.has(state.selectedFloorBranch) && activeBranches.length) {
      state.selectedFloorBranch = activeBranches[0][0];
    }
    document.getElementById("branch-floor-tabs").innerHTML = activeBranches.map(b =>
      `<button class="pill-tab ${b[0] === state.selectedFloorBranch ? "active" : ""}" onclick="window.selectFloorBranch('${b[0]}')">${esc(b[1])}</button>`
    ).join("");

    const coords = [
      { x: 165, y: 24, w: 66, h: 52 }, { x: 245, y: 24, w: 66, h: 52 },
      { x: 165, y: 94, w: 66, h: 52 }, { x: 245, y: 94, w: 66, h: 52 },
      { x: 24, y: 170, w: 86, h: 54 }, { x: 126, y: 170, w: 86, h: 54 },
      { x: 228, y: 170, w: 86, h: 54 }, { x: 24, y: 244, w: 86, h: 54 },
      { x: 126, y: 244, w: 86, h: 54 }, { x: 228, y: 244, w: 86, h: 54 }
    ];
    const brTables = A.tableRows.filter(t => t.branch === state.selectedFloorBranch)
      .sort((a, b) => a.id.localeCompare(b.id));

    document.getElementById("interactive-tables-layer").innerHTML = brTables.map((t, idx) => {
      const c = coords[idx % coords.length];
      const cls = t.util >= 60 ? "high" : (t.util >= 40 ? "mid" : "low");
      const shortId = t.id.split("-").pop();
      return `
        <div class="table-node ${cls} ${state.selectedTable === t.id ? "selected" : ""}"
             style="left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${c.h}px"
             onclick="window.selectFloorTable('${t.id}')">
          <span>${shortId}</span>
          <span class="sub">${pct(t.util, 0)} · ${t.seats}k</span>
        </div>`;
    }).join("");

    const top = A.tableRows.slice(0, 10).reverse();
    plot("ch-table-util", [{
      x: top.map(t => t.util), y: top.map(t => t.id), type: "bar", orientation: "h",
      marker: { color: PAL.navy }, text: top.map(t => pct(t.util)), textposition: "auto"
    }], { margin: { l: 92, r: 18, t: 20, b: 38 } });

    const occRows = Object.keys(A.branch).map(id => {
      const sub = A.done.filter(o => o.branch === id && o.channel === "Dine-in");
      const days = new Set(sub.map(o => o.date + "|" + o.table)).size;
      const tbl = TABLES.filter(t => t.branch === id).length;
      return { id, occ: days / Math.max(1, tbl * A.nDays) * 100 };
    }).sort((a, b) => b.occ - a.occ);
    plot("ch-branch-occ", [{
      x: occRows.map(r => BRANCH[r.id]), y: occRows.map(r => r.occ), type: "bar",
      marker: { color: PAL.amber }, text: occRows.map(r => pct(r.occ)), textposition: "auto"
    }], { yaxis: { ticksuffix: "%" } });

    const byType = {};
    A.tableRows.forEach(t => {
      byType[t.type] = byType[t.type] || { sum: 0, n: 0 };
      byType[t.type].sum += t.util;
      byType[t.type].n++;
    });
    const types = Object.entries(byType).map(([k, v]) => ({ type: k, util: v.sum / v.n })).sort((a, b) => b.util - a.util);
    plot("ch-table-type", [{
      x: types.map(t => t.type), y: types.map(t => t.util), type: "bar",
      marker: { color: PAL.green }, text: types.map(t => pct(t.util)), textposition: "auto"
    }], { yaxis: { ticksuffix: "%" } });

    document.getElementById("tbl-table").innerHTML = `
      <table class="data-table"><thead><tr><th>Meja</th><th>Tipe</th><th class="num">Kursi</th><th class="num">Hari Terpakai</th><th class="num">Utilisasi</th></tr></thead>
      <tbody>${A.tableRows.slice(0, 10).map(t => `<tr><td><b>${esc(t.id)}</b></td><td>${esc(t.type)}</td><td class="num">${t.seats}</td><td class="num">${t.days}</td><td class="num">${pct(t.util)}</td></tr>`).join("")}</tbody></table>`;
  }

  function renderKitchen(A) {
    const stations = {
      "Bakaran & Sate": { cats: ["Sate"], qty: 0, rev: 0 },
      "Nasi & Makanan": { cats: ["Makanan"], qty: 0, rev: 0 },
      "Gorengan & Camilan": { cats: ["Camilan", "Gorengan & Lauk"], qty: 0, rev: 0 },
      "Wedang & Minuman": { cats: ["Minuman"], qty: 0, rev: 0 }
    };
    let totalPortions = 0;
    Object.values(A.menuSold).forEach(m => {
      totalPortions += m.qty;
      for (const st of Object.values(stations)) {
        if (st.cats.includes(m.cat)) { st.qty += m.qty; st.rev += m.rev; }
      }
    });

    document.getElementById("kitchen-station-grid").innerHTML = Object.entries(stations).map(([name, s]) => `
      <div class="station-card">
        <div class="st-head"><span class="st-title">${esc(name)}</span><span class="badge-pill info">${pct(totalPortions ? s.qty / totalPortions * 100 : 0)}</span></div>
        <div class="st-val">${fmt(s.qty)} porsi</div>
        <div class="st-sub">Kontribusi omzet ${rp(s.rev)}</div>
      </div>
    `).join("");

    const topLate = A.lateOrders.slice().sort((a, b) => b.prep - a.prep).slice(0, 12);
    document.getElementById("kitchen-late-list").innerHTML = topLate.length ? topLate.map(o => {
      const items = (ITEMS_BY_OID[o.id] || []).map(i => `${(MENUS[i.mid] || {}).name || i.mid} x${i.qty}`).join(", ");
      return `
        <div class="ticket-row">
          <div style="display:flex;justify-content:space-between;font-weight:700;font-size:12.5px">
            <span>#${esc(o.id)} · ${esc(BRANCH[o.branch])} (${esc(o.table || o.channel)})</span>
            <span style="color:var(--red)">${des(o.prep, 0)} menit</span>
          </div>
          <div style="font-size:11.5px;color:var(--muted);margin-top:2px">${tgl(o.date)} ${String(o.hour).padStart(2, "0")}:00 · ${esc(items)}</div>
        </div>`;
    }).join("") : '<p style="color:var(--muted)">Tidak ada pesanan melebihi 20 menit pada filter ini.</p>';

    const bins = Array.from({ length: 28 }, (_, i) => i * 2);
    const counts = bins.map((b, i) => A.done.filter(o => o.prep >= b && (i === bins.length - 1 || o.prep < bins[i + 1])).length);
    plot("ch-prep", [{
      x: bins.map(b => b + "–" + (b + 2)), y: counts, type: "bar", marker: { color: PAL.amber }
    }], {
      yaxis: { tickformat: ",d" },
      shapes: [{ type: "line", x0: "18–20", x1: "18–20", y0: 0, y1: 1, yref: "paper", line: { color: PAL.red, width: 2, dash: "dash" } }]
    });

    const boxes = Array.from(state.branches).filter(id => A.done.some(o => o.branch === id)).map(id => ({
      y: A.done.filter(o => o.branch === id).map(o => o.prep), type: "box", name: BRANCH[id],
      marker: { color: PAL.navy }, line: { color: PAL.navy }, boxmean: true
    }));
    plot("ch-prep-box", boxes, { yaxis: { title: { text: "Menit" } } });

    plot("ch-late-hour", [{
      x: A.hours.map(h => h + ":00"), y: A.hours.map(h => A.hour[h] ? A.hour[h].late : 0),
      type: "bar", marker: { color: PAL.red },
      text: A.hours.map(h => A.hour[h] ? pct(A.hour[h].late / Math.max(1, A.hour[h].orders) * 100, 0) : "0%"), textposition: "auto"
    }], { yaxis: { tickformat: ",d" } });
  }

  function renderInventoryTable(A) {
    const rows = state.invFilter === "Semua" ? A.inv : A.inv.filter(r => r.status === state.invFilter);
    const sorted = rows.slice().sort((a, b) => (a.stock / Math.max(1, a.min)) - (b.stock / Math.max(1, b.min)));
    document.getElementById("tbody-inventory").innerHTML = sorted.map(r => {
      const ratio = r.min ? Math.min(100, (r.stock / (r.min * 2)) * 100) : 100;
      const cls = r.status === "Kritis" ? "delayed" : (r.status === "Menipis" ? "progress" : "ready");
      const barCol = r.status === "Kritis" ? PAL.red : (r.status === "Menipis" ? PAL.amber : PAL.green);
      return `
        <tr>
          <td><b>${esc(r.name)}</b></td>
          <td>${esc(BRANCH[r.branch] || r.branch)}</td>
          <td>${fmt(r.stock)} / ${fmt(r.min)} ${esc(r.unit)}</td>
          <td><div class="stock-bar-wrap"><div class="stock-bar-fill" style="width:${ratio}%;background:${barCol}"></div></div>${des(r.min ? r.stock / r.min : 1, 1)}x</td>
          <td><span class="status-pill ${cls}">${esc(r.status)}</span></td>
          <td class="num">${rp(r.val)}</td>
        </tr>`;
    }).join("");
  }

  function renderInventory(A) {
    renderInventoryTable(A);
    const crit = A.invCrit.length, low = A.invLow.length, aman = A.inv.length - crit - low;
    plot("ch-inv-donut", [{
      labels: ["Aman", "Menipis", "Kritis"], values: [aman, low, crit], type: "pie", hole: 0.52,
      marker: { colors: [PAL.green, PAL.amber, PAL.red] }, textinfo: "label+percent"
    }], { margin: { l: 10, r: 10, t: 15, b: 15 } });

    const brInv = Array.from(state.branches).map(id => ({
      name: BRANCH[id], val: sum(A.inv.filter(r => r.branch === id), r => r.val)
    }));
    plot("ch-inv-branch", [{
      x: brInv.map(b => b.name), y: brInv.map(b => b.val), type: "bar", marker: { color: PAL.navy }
    }], { yaxis: { tickformat: ",d" } });
  }

  function renderSales(A) {
    const dates = Object.keys(A.daily).sort();
    const rev = dates.map(d => A.daily[d].revenue);
    const ma = rev.map((_, i) => sum(rev.slice(Math.max(0, i - 6), i + 1), x => x) / Math.min(7, i + 1));
    plot("ch-sales-trend", [
      { x: dates, y: rev, type: "scatter", mode: "lines+markers", name: "Revenue", line: { color: PAL.navy, width: 2.3 } },
      { x: dates, y: ma, type: "scatter", mode: "lines", name: "MA 7 Hari", line: { color: PAL.amber, dash: "dash" } }
    ], { showlegend: true, legend: { orientation: "h", y: 1.14, x: 0 }, yaxis: { tickformat: ",d" } });

    const cats = Object.entries(A.cat).sort((a, b) => b[1] - a[1]);
    plot("ch-cat-share", [{
      labels: cats.map(c => c[0]), values: cats.map(c => c[1]), type: "pie", hole: 0.48,
      marker: { colors: cats.map(c => CAT_COLORS[c[0]] || PAL.navy) }, textinfo: "label+percent"
    }], { margin: { l: 15, r: 15, t: 20, b: 20 } });

    const topMenu = Object.values(A.menuSold).sort((a, b) => b.rev - a.rev).slice(0, 10).reverse();
    plot("ch-top-menu-bar", [{
      x: topMenu.map(m => m.rev), y: topMenu.map(m => m.name), type: "bar", orientation: "h",
      marker: { color: PAL.navy }, text: topMenu.map(m => rp(m.rev)), textposition: "auto"
    }], { margin: { l: 135, r: 18, t: 18, b: 36 }, xaxis: { tickformat: ",d" } });

    plot("ch-orders-channel-trend", [
      { x: dates, y: dates.map(d => A.daily[d].Dine), type: "bar", name: "Dine-in", marker: { color: PAL.navy } },
      { x: dates, y: dates.map(d => A.daily[d].Takeaway), type: "bar", name: "Takeaway", marker: { color: PAL.amber } },
      { x: dates, y: dates.map(d => A.daily[d].Delivery), type: "bar", name: "Delivery", marker: { color: PAL.maroon } }
    ], { barmode: "stack", showlegend: true, legend: { orientation: "h", y: 1.14, x: 0 }, yaxis: { tickformat: ",d" } });

    const br = Object.keys(A.branch).map(id => ({ name: BRANCH[id], rev: A.branch[id].revenue })).sort((a, b) => a.rev - b.rev);
    plot("ch-branch-rank", [{
      x: br.map(b => b.rev), y: br.map(b => b.name), type: "bar", orientation: "h",
      marker: { color: PAL.green }, text: br.map(b => rp(b.rev)), textposition: "auto"
    }], { margin: { l: 120, r: 18, t: 18, b: 36 }, xaxis: { tickformat: ",d" } });

    const groups = [
      ["Tanpa diskon", o => o.disc === 0],
      ["Diskon <= 5%", o => o.disc > 0 && o.discPct <= 5],
      ["Diskon > 5–10%", o => o.discPct > 5 && o.discPct <= 10],
      ["Diskon > 10%", o => o.discPct > 10]
    ];
    plot("ch-discount", [{
      x: groups.map(g => g[0]), y: groups.map(g => A.done.filter(g[1]).length),
      type: "bar", marker: { color: [PAL.navy, PAL.amber, PAL.amber, PAL.maroon] }, textposition: "auto"
    }], { yaxis: { tickformat: ",d" } });
  }

  function renderProfit(A) {
    const dates = Object.keys(A.daily).sort();
    plot("ch-sales-vs-cost", [
      { x: dates, y: dates.map(d => A.daily[d].revenue), type: "scatter", mode: "lines", name: "Revenue", line: { color: PAL.navy, width: 2.3 } },
      { x: dates, y: dates.map(d => A.daily[d].cost), type: "scatter", mode: "lines", name: "Food Cost", line: { color: PAL.maroon, width: 2 } }
    ], { showlegend: true, legend: { orientation: "h", y: 1.14, x: 0 }, yaxis: { tickformat: ",d" } });

    plot("ch-cost-donut", [{
      labels: ["Laba Kotor", "Biaya Bahan (Food Cost)"], values: [A.gross, A.cost],
      type: "pie", hole: 0.52, marker: { colors: [PAL.green, PAL.maroon] }, textinfo: "label+percent"
    }], { margin: { l: 15, r: 15, t: 20, b: 20 } });

    const allMenus = D.menus.map(m => {
      const sold = A.menuSold[m[0]] || { qty: 0 };
      return { name: m[1], cat: m[2], price: m[3], cost: m[4], margin: m[6], qty: sold.qty };
    }).sort((a, b) => a.margin - b.margin);

    document.getElementById("tbody-menu-profit").innerHTML = allMenus.map(m => {
      const cls = m.margin >= 60 ? "ready" : (m.margin >= 55 ? "progress" : "delayed");
      const txt = m.margin >= 60 ? "Sangat Baik" : (m.margin >= 55 ? "Sesuai Target" : "Di Bawah 55%");
      return `
        <tr>
          <td><b>${esc(m.name)}</b></td>
          <td>${esc(m.cat)}</td>
          <td class="num">${fmt(m.qty)}</td>
          <td class="num">${rp(m.price)}</td>
          <td class="num">${rp(m.cost)}</td>
          <td class="num"><b>${pct(m.margin)}</b></td>
          <td><span class="status-pill ${cls}">${txt}</span></td>
        </tr>`;
    }).join("");

    const ids = Object.keys(A.branch).sort();
    plot("ch-profit-branch", [{
      x: ids.map(id => BRANCH[id]), y: ids.map(id => A.branch[id].revenue - A.branch[id].cost),
      type: "bar", marker: { color: PAL.green }, text: ids.map(id => rp(A.branch[id].revenue - A.branch[id].cost)), textposition: "auto"
    }], { yaxis: { tickformat: ",d" } });

    plot("ch-margin-branch", [{
      x: ids.map(id => BRANCH[id]),
      y: ids.map(id => A.branch[id].revenue ? (A.branch[id].revenue - A.branch[id].cost) / A.branch[id].revenue * 100 : 0),
      type: "bar", marker: { color: PAL.navy },
      text: ids.map(id => pct(A.branch[id].revenue ? (A.branch[id].revenue - A.branch[id].cost) / A.branch[id].revenue * 100 : 0)), textposition: "auto"
    }], { yaxis: { ticksuffix: "%" } });

    const rc = [1, 2, 3, 4, 5].map(r => A.fb.filter(f => f.rating === r).length);
    plot("ch-rating-dist", [{
      x: ["1★", "2★", "3★", "4★", "5★"], y: rc, type: "bar",
      marker: { color: [PAL.red, PAL.red, PAL.amber, PAL.green, PAL.navy] }, text: rc.map(fmt), textposition: "auto"
    }], { yaxis: { tickformat: ",d" } });

    const brIds = Object.keys(A.branchRating).sort();
    plot("ch-rating-branch", [{
      x: brIds.map(id => BRANCH[id]), y: brIds.map(id => A.branchRating[id].sum / A.branchRating[id].n),
      type: "bar", marker: { color: PAL.amber }, text: brIds.map(id => des(A.branchRating[id].sum / A.branchRating[id].n, 2)), textposition: "auto"
    }], { yaxis: { range: [0, 5] } });

    const w = A.words.slice().reverse();
    plot("ch-words", [{
      x: w.map(x => x[1]), y: w.map(x => x[0]), type: "bar", orientation: "h", marker: { color: PAL.maroon }
    }], { margin: { l: 105, r: 18, t: 18, b: 36 }, xaxis: { tickformat: ",d" } });

    const lowFb = A.fb.filter(f => f.rating <= 3).sort((a, b) => a.rating - b.rating).slice(0, 8);
    document.getElementById("customer-reviews-box").innerHTML = lowFb.length ? lowFb.map(f => `
      <div style="background:var(--surface-warm);padding:9px 11px;border-radius:8px;border-left:3px solid var(--amber)">
        <div style="font-size:11px;color:var(--muted)">${"★".repeat(f.rating)}${"☆".repeat(5 - f.rating)} · ${esc(BRANCH[ORDER_BRANCH[f.oid]] || "-")} · ${tgl(ORDER_DATE[f.oid] || "")}</div>
        <div style="font-size:12px;margin-top:2px">"${esc(f.text)}"</div>
      </div>
    `).join("") : '<p style="color:var(--muted)">Tidak ada ulasan 1–3 bintang pada filter ini.</p>';
  }

  const RENDER_MAP = {
    overview: renderOverview, orders: renderOrders, tables: renderTables,
    kitchen: renderKitchen, inventory: renderInventory, sales: renderSales, profit: renderProfit
  };
  const rendered = {};
  let currentTab = "overview";
  let curA = null;

  function activateTab(tab) {
    currentTab = tab;
    document.querySelectorAll(".sidenav .tab").forEach(b => b.classList.toggle("active", b.dataset.hal === tab));
    document.querySelectorAll(".halaman").forEach(p => p.classList.toggle("aktif", p.id === "hal-" + tab));
    if (!rendered[tab] && RENDER_MAP[tab]) {
      RENDER_MAP[tab](curA);
      rendered[tab] = true;
    }
  }

  function refresh() {
    curA = build();
    renderKPI(curA);
    Object.keys(rendered).forEach(k => { rendered[k] = false; });
    const brNames = Array.from(state.branches).map(id => BRANCH[id]).join(", ") || "tidak ada cabang";
    document.getElementById("filter-aktif").textContent =
      `Menampilkan ${tgl(state.start)}–${tgl(state.end)} · ${brNames} · ${state.channel === "Semua" ? "semua kanal" : state.channel} · ${fmt(curA.done.length)} pesanan selesai`;
    activateTab(currentTab);
  }

  function setupInteractions() {
    document.querySelectorAll("#order-filter-pills button").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#order-filter-pills button").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        state.orderFilter = btn.dataset.of;
        renderOrdersTable(curA);
      });
    });

    document.querySelectorAll("#inv-filter-pills button").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#inv-filter-pills button").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        state.invFilter = btn.dataset.if;
        renderInventoryTable(curA);
      });
    });

    const searchInput = document.getElementById("global-search");
    const resultsModal = document.getElementById("search-results-modal");
    searchInput.addEventListener("input", e => {
      const q = e.target.value.toLowerCase().trim();
      if (!q) { resultsModal.style.display = "none"; return; }
      const mMenus = D.menus.filter(m => m[1].toLowerCase().includes(q)).slice(0, 4);
      const mTables = TABLES.filter(t => t.id.toLowerCase().includes(q)).slice(0, 3);
      const mInv = INV.filter(i => i.name.toLowerCase().includes(q)).slice(0, 3);
      let html = "";
      if (mMenus.length) {
        html += '<div class="search-result-group">Menu</div>' + mMenus.map(m =>
          `<div class="search-result-item" onclick="document.querySelector('[data-hal=profit]').click();document.getElementById('search-results-modal').style.display='none'"><b>${esc(m[1])}</b><span>${rp(m[3])}</span></div>`
        ).join("");
      }
      if (mTables.length) {
        html += '<div class="search-result-group">Meja</div>' + mTables.map(t =>
          `<div class="search-result-item" onclick="window.selectFloorTable('${t.id}');document.querySelector('[data-hal=tables]').click();document.getElementById('search-results-modal').style.display='none'"><b>${esc(t.id)}</b><span>${t.seats} kursi</span></div>`
        ).join("");
      }
      if (mInv.length) {
        html += '<div class="search-result-group">Bahan Baku</div>' + mInv.map(i =>
          `<div class="search-result-item" onclick="document.querySelector('[data-hal=inventory]').click();document.getElementById('search-results-modal').style.display='none'"><b>${esc(i.name)} (${esc(BRANCH[i.branch])})</b><span>${fmt(i.stock)} ${esc(i.unit)}</span></div>`
        ).join("");
      }
      if (!html) html = '<div style="padding:12px;text-align:center;color:var(--muted)">Tidak ada hasil untuk "' + esc(q) + '"</div>';
      resultsModal.innerHTML = html;
      resultsModal.style.display = "block";
    });

    const bellBtn = document.getElementById("btn-bell");
    const alertsDrop = document.getElementById("alerts-dropdown");
    bellBtn.addEventListener("click", () => {
      alertsDrop.style.display = alertsDrop.style.display === "block" ? "none" : "block";
    });
    document.addEventListener("click", e => {
      if (!searchInput.contains(e.target) && !resultsModal.contains(e.target)) resultsModal.style.display = "none";
      if (!bellBtn.contains(e.target) && !alertsDrop.contains(e.target)) alertsDrop.style.display = "none";
    });
  }

  function init() {
    const fM = document.getElementById("f-mulai"), fA = document.getElementById("f-akhir");
    fM.min = D.period[0]; fM.max = D.period[1]; fM.value = state.start;
    fA.min = D.period[0]; fA.max = D.period[1]; fA.value = state.end;
    fM.addEventListener("change", () => { state.start = fM.value || D.period[0]; refresh(); });
    fA.addEventListener("change", () => { state.end = fA.value || D.period[1]; refresh(); });

    const brWrap = document.getElementById("f-cabang");
    brWrap.innerHTML = D.branches.map(b => `<label><input type="checkbox" value="${b[0]}" checked /> ${esc(b[1])}</label>`).join("");
    brWrap.addEventListener("change", () => {
      state.branches = new Set(Array.from(brWrap.querySelectorAll("input")).filter(c => c.checked).map(c => c.value));
      refresh();
    });

    document.getElementById("f-kanal").addEventListener("change", e => { state.channel = e.target.value; refresh(); });
    document.getElementById("btn-reset").addEventListener("click", () => {
      state.start = D.period[0]; state.end = D.period[1];
      state.branches = new Set(D.branches.map(b => b[0])); state.channel = "Semua";
      fM.value = state.start; fA.value = state.end;
      brWrap.querySelectorAll("input").forEach(c => { c.checked = true; });
      document.getElementById("f-kanal").value = "Semua";
      refresh();
    });
    document.getElementById("btn-print").addEventListener("click", () => window.print());
    document.querySelectorAll(".sidenav .tab").forEach(b => b.addEventListener("click", () => activateTab(b.dataset.hal)));
    document.getElementById("periode-side").textContent = `${tgl(D.period[0])} – ${tgl(D.period[1])} 2026`;
    document.getElementById("periode-chip").textContent = `${tgl(D.period[0])}–${tgl(D.period[1])} 2026`;

    setupInteractions();
    refresh();
  }

  if (typeof window !== "undefined") window.__SENJA = { build, state, ORDERS, ITEMS, FEEDBACK: FEED, MENUS, TABLES, D };
  if (typeof document !== "undefined" && document.getElementById("kpi-grid")) init();
})();
"""


def build_html() -> Path:
    payload = build_payload()
    plotly_js = PLOTLY.read_text(encoding="utf-8")
    data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (
        "<!doctype html>\n<html lang=\"id\">\n<head>\n<meta charset=\"utf-8\" />\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />\n"
        "<meta name=\"color-scheme\" content=\"light\" />\n"
        "<link rel=\"icon\" href=\"data:,\" />\n"
        "<title>Dashboard Angkringan Senja</title>\n"
        f"<style>{CSS}</style>\n</head>\n<body>\n"
        + BODY.replace("__LOGO__", logo_data_uri())
        + "\n<script>" + plotly_js + "</script>\n"
        + "<script>const DATA = " + data_json + ";</script>\n"
        + "<script>" + APP_JS + "</script>\n</body>\n</html>\n"
    )
    OUT.write_text(html, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    path = build_html()
    print(f"Dashboard HTML: {path} ({path.stat().st_size/1e6:.2f} MB)")
