import io
import warnings

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="Brokerage Data Analyzer",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Brokerage Data Analyzer")
st.caption("Upload a CSV or Excel file to explore, analyze, and export your data.")

# ── File upload ────────────────────────────────────────────────────────────────

uploaded = st.sidebar.file_uploader(
    "Upload file (CSV or Excel)",
    type=["csv", "xlsx", "xls"],
    help="Supports .csv, .xlsx, .xls",
)

SAMPLE_PATH = "global_brokerage_dataset.xlsx"


@st.cache_data
def load_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    if filename.endswith(".csv"):
        return pd.read_csv(io.BytesIO(file_bytes))
    return pd.read_excel(io.BytesIO(file_bytes))


@st.cache_data
def load_sample() -> pd.DataFrame:
    return pd.read_excel(SAMPLE_PATH)


if uploaded:
    df_raw = load_file(uploaded.read(), uploaded.name)
    st.sidebar.success(f"Loaded **{uploaded.name}**")
else:
    df_raw = load_sample()
    st.sidebar.info("Using sample dataset `global_brokerage_dataset.xlsx`")

df_raw = df_raw.copy()

# Detect and parse date columns
for col in df_raw.columns:
    if "date" in col.lower() or "time" in col.lower():
        try:
            df_raw[col] = pd.to_datetime(df_raw[col])
        except Exception:
            pass

# Column type lists — computed once, used across all tabs
num_cols = df_raw.select_dtypes(include="number").columns.tolist()
cat_cols = df_raw.select_dtypes(include=["object", "category"]).columns.tolist()
date_cols = [c for c in df_raw.columns if pd.api.types.is_datetime64_any_dtype(df_raw[c])]

# Sidebar dataset summary
st.sidebar.markdown("---")
st.sidebar.markdown(
    f"**Rows:** {df_raw.shape[0]:,}  \n"
    f"**Columns:** {df_raw.shape[1]}  \n"
    f"**Missing values:** {int(df_raw.isna().sum().sum())}"
)

# ── Tabs ───────────────────────────────────────────────────────────────────────

tab_overview, tab_analytics, tab_filter, tab_insights, tab_export = st.tabs(
    ["📋 Overview", "📈 Analytics", "🔍 Filter & Sort", "💡 Insights", "⬇️ Export"]
)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
with tab_overview:
    st.subheader("Data Overview")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{df_raw.shape[0]:,}")
    c2.metric("Columns", df_raw.shape[1])
    c3.metric("Missing values", int(df_raw.isna().sum().sum()))
    c4.metric("Duplicate rows", int(df_raw.duplicated().sum()))

    st.markdown("#### First 10 rows")
    st.dataframe(df_raw.head(10), use_container_width=True)

    st.markdown("#### Column info")
    info = pd.DataFrame(
        {
            "Type": df_raw.dtypes.astype(str),
            "Non-null": df_raw.notna().sum(),
            "Null": df_raw.isna().sum(),
            "Null %": (df_raw.isna().mean() * 100).round(1).astype(str) + "%",
            "Unique values": df_raw.nunique(),
        }
    )
    st.dataframe(info, use_container_width=True)

    st.markdown("#### Summary statistics (numeric columns)")
    if num_cols:
        st.dataframe(df_raw[num_cols].describe().round(2), use_container_width=True)
    else:
        st.info("No numeric columns found.")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — ANALYTICS
# ══════════════════════════════════════════════════════════════════════════════
with tab_analytics:
    st.subheader("Analytics")

    if not num_cols:
        st.warning("No numeric columns found in this dataset.")
    else:
        # ── Top / bottom values
        st.markdown("#### Top / Bottom values")
        col_a, col_b, col_c = st.columns([2, 1, 1])
        metric_col = col_a.selectbox("Metric", num_cols, key="metric_topbot")
        n_rows = col_b.number_input("N rows", min_value=1, max_value=50, value=5, key="n_topbot")
        direction = col_c.radio("Direction", ["Top", "Bottom"], horizontal=True, key="dir_topbot")

        sorted_df = df_raw.sort_values(metric_col, ascending=(direction == "Bottom"))
        st.dataframe(sorted_df.head(int(n_rows)), use_container_width=True)

        # ── Group by category
        st.markdown("#### Group by category")
        if cat_cols:
            col_g1, col_g2, col_g3 = st.columns(3)
            group_col = col_g1.selectbox("Group by", cat_cols, key="grp_col")
            agg_col = col_g2.selectbox("Metric", num_cols, key="grp_metric")
            agg_fn = col_g3.selectbox(
                "Aggregation", ["sum", "mean", "median", "count", "max", "min"], key="grp_agg"
            )

            grouped = (
                df_raw.groupby(group_col)[agg_col]
                .agg(agg_fn)
                .reset_index()
                .sort_values(agg_col, ascending=False)
            )
            grouped.columns = [group_col, f"{agg_fn}({agg_col})"]

            c_tbl, c_chart = st.columns([1, 2])
            c_tbl.dataframe(grouped, use_container_width=True)
            fig = px.bar(
                grouped,
                x=group_col,
                y=f"{agg_fn}({agg_col})",
                color=group_col,
                title=f"{agg_fn}({agg_col}) by {group_col}",
            )
            c_chart.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No categorical columns found for grouping.")

        # ── Time dynamics
        st.markdown("#### Time dynamics")
        if date_cols:
            col_t1, col_t2, col_t3 = st.columns(3)
            date_col = col_t1.selectbox("Date column", date_cols, key="time_date")
            time_metric = col_t2.selectbox("Metric", num_cols, key="time_metric")
            freq_map = {"Day": "D", "Week": "W", "Month": "ME", "Quarter": "QE"}
            freq_label = col_t3.selectbox(
                "Frequency", list(freq_map.keys()), index=2, key="time_freq"
            )
            freq = freq_map[freq_label]

            time_series = (
                df_raw.set_index(date_col)[time_metric]
                .resample(freq)
                .sum()
                .reset_index()
            )
            fig2 = px.line(
                time_series,
                x=date_col,
                y=time_metric,
                markers=True,
                title=f"{time_metric} over time ({freq_label})",
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No date columns detected for time-series analysis.")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — FILTER & SORT
# ══════════════════════════════════════════════════════════════════════════════
with tab_filter:
    st.subheader("Filter & Sort")

    with st.expander("Filters", expanded=True):
        filtered_df = df_raw.copy()

        # Categorical filters
        for col in cat_cols:
            unique_vals = sorted(df_raw[col].dropna().unique().tolist())
            if len(unique_vals) <= 30:
                chosen = st.multiselect(
                    col,
                    unique_vals,
                    default=unique_vals,
                    key=f"filter_{col}",
                )
                if chosen:
                    filtered_df = filtered_df[filtered_df[col].isin(chosen)]
                else:
                    st.warning(f"No values selected for `{col}` — showing all rows for this column.")

        # Numeric range filters
        for col in num_cols:
            col_min = float(df_raw[col].min())
            col_max = float(df_raw[col].max())
            if col_min < col_max:
                low, high = st.slider(
                    f"{col} range",
                    col_min,
                    col_max,
                    (col_min, col_max),
                    key=f"range_{col}",
                )
                filtered_df = filtered_df[
                    (filtered_df[col] >= low) & (filtered_df[col] <= high)
                ]

        # Date range filters
        for col in date_cols:
            d_min = df_raw[col].min().date()
            d_max = df_raw[col].max().date()
            if d_min < d_max:
                date_range = st.date_input(
                    f"{col} range",
                    value=(d_min, d_max),
                    min_value=d_min,
                    max_value=d_max,
                    key=f"date_{col}",
                )
                # date_input returns a single date while user is mid-selection; guard against that
                if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
                    d_from, d_to = date_range
                    filtered_df = filtered_df[
                        (filtered_df[col].dt.date >= d_from)
                        & (filtered_df[col].dt.date <= d_to)
                    ]

    # Sort controls
    col_s1, col_s2 = st.columns(2)
    sort_col = col_s1.selectbox("Sort by", df_raw.columns.tolist(), key="sort_col")
    sort_asc = col_s2.radio("Order", ["Ascending", "Descending"], horizontal=True, key="sort_ord")
    filtered_df = filtered_df.sort_values(sort_col, ascending=(sort_asc == "Ascending"))

    st.caption(f"Showing **{len(filtered_df):,}** of **{len(df_raw):,}** rows")

    if filtered_df.empty:
        st.warning("No rows match the current filters.")
    else:
        st.dataframe(filtered_df, use_container_width=True)

    # Persist for Export tab
    st.session_state["filtered_df"] = filtered_df

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — INSIGHTS
# ══════════════════════════════════════════════════════════════════════════════
with tab_insights:
    st.subheader("Auto-generated Insights")

    insight_list = []

    # 1 — Most volatile metric (highest coefficient of variation)
    if num_cols:
        cv = (df_raw[num_cols].std() / df_raw[num_cols].mean().abs()).dropna()
        if not cv.empty:
            most_volatile = cv.idxmax()
            insight_list.append(
                f"**Most volatile metric:** `{most_volatile}` has the highest coefficient of variation "
                f"({cv[most_volatile]:.2%}), meaning it fluctuates the most relative to its average."
            )

    # 2 — Best / worst single trade by PnL
    pnl_col = next((c for c in df_raw.columns if "pnl" in c.lower()), None)
    if pnl_col:
        id_col = next(
            (c for c in df_raw.columns if "client" in c.lower() or c.lower().endswith("id")),
            df_raw.columns[0],
        )
        best_row = df_raw.loc[df_raw[pnl_col].idxmax()]
        worst_row = df_raw.loc[df_raw[pnl_col].idxmin()]
        insight_list.append(
            f"**Best single trade (PnL):** `{best_row[id_col]}` — PnL = **{best_row[pnl_col]:,.2f}**"
        )
        insight_list.append(
            f"**Worst single trade (PnL):** `{worst_row[id_col]}` — PnL = **{worst_row[pnl_col]:,.2f}**"
        )

    # 3 — Top region by transaction value
    region_col = next((c for c in df_raw.columns if "region" in c.lower()), None)
    val_col = next((c for c in df_raw.columns if "value" in c.lower() or "amount" in c.lower()), None)
    if region_col and val_col:
        region_totals = df_raw.groupby(region_col)[val_col].sum()
        top_region = region_totals.idxmax()
        insight_list.append(
            f"**Top region by transaction volume:** `{top_region}` — total value **{region_totals[top_region]:,.2f}**"
        )

    # 4 — Most traded asset
    asset_col = next((c for c in df_raw.columns if "asset" in c.lower() or "symbol" in c.lower()), None)
    if asset_col:
        asset_counts = df_raw[asset_col].value_counts()
        insight_list.append(
            f"**Most traded asset:** `{asset_counts.index[0]}` — **{asset_counts.iloc[0]}** transactions."
        )

    # 5 — Transaction type breakdown (exact name match first, then fuzzy)
    type_col = next(
        (c for c in df_raw.columns if c.lower() in ("transaction_type", "type", "side")), None
    )
    if type_col is None:
        type_col = next((c for c in df_raw.columns if "type" in c.lower()), None)
    if type_col:
        type_counts = df_raw[type_col].value_counts()
        counts_str = ", ".join([f"`{k}`: {v}" for k, v in type_counts.items()])
        insight_list.append(f"**Transaction type breakdown:** {counts_str}")

    # 6 — Data completeness
    null_pct = (df_raw.isna().mean() * 100).round(1)
    high_null = null_pct[null_pct > 10]
    if not high_null.empty:
        cols_str = ", ".join([f"`{c}` ({v}%)" for c, v in high_null.items()])
        insight_list.append(
            f"**High missing-data columns:** {cols_str} — consider imputation or exclusion."
        )
    else:
        insight_list.append(
            "**Data completeness:** No column has more than 10% missing values. Dataset is clean."
        )

    # 7 — Time span
    if date_cols:
        dc = date_cols[0]
        span = (df_raw[dc].max() - df_raw[dc].min()).days
        insight_list.append(
            f"**Time span:** data covers **{span} days** "
            f"({df_raw[dc].min().date()} → {df_raw[dc].max().date()})."
        )

    # 8 — Strongest correlation pair
    if len(num_cols) >= 2:
        corr_abs = df_raw[num_cols].corr().abs()
        mask = np.triu(np.ones(corr_abs.shape), k=1).astype(bool)
        corr_pairs = corr_abs.where(mask).stack()
        if not corr_pairs.empty and corr_pairs.max() > 0.7:
            top_pair = corr_pairs.idxmax()
            insight_list.append(
                f"**Strong correlation:** `{top_pair[0]}` and `{top_pair[1]}` are highly correlated "
                f"(r = {corr_pairs.max():.2f}), which may indicate redundancy."
            )

    for i, text in enumerate(insight_list, 1):
        st.info(f"{i}. {text}")

    # Correlation heatmap
    if len(num_cols) >= 2:
        st.markdown("#### Correlation heatmap")
        corr_matrix = df_raw[num_cols].corr().round(2)
        fig_corr = px.imshow(
            corr_matrix,
            text_auto=True,
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            title="Pearson correlation between numeric columns",
        )
        st.plotly_chart(fig_corr, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — EXPORT
# ══════════════════════════════════════════════════════════════════════════════
with tab_export:
    st.subheader("Export")

    export_df = st.session_state.get("filtered_df", df_raw)
    st.caption(
        f"Exporting **{len(export_df):,}** rows. "
        "To narrow this down, apply filters in the Filter & Sort tab first."
    )

    col_e1, col_e2 = st.columns(2)

    # ── CSV
    with col_e1:
        st.markdown("#### Filtered dataset (CSV)")
        csv_bytes = export_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv_bytes,
            file_name="filtered_data.csv",
            mime="text/csv",
        )

    # ── Excel (single sheet)
    with col_e2:
        st.markdown("#### Filtered dataset (Excel)")
        excel_buf = io.BytesIO()
        with pd.ExcelWriter(excel_buf, engine="xlsxwriter") as writer:
            export_df.to_excel(writer, index=False, sheet_name="Filtered Data")
        st.download_button(
            label="⬇️ Download Excel",
            data=excel_buf.getvalue(),
            file_name="filtered_data.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    # ── Full report (Excel, 3 sheets)
    st.markdown("#### Full summary report (Excel, 3 sheets)")
    report_buf = io.BytesIO()
    with pd.ExcelWriter(report_buf, engine="xlsxwriter") as writer:
        export_df.to_excel(writer, index=False, sheet_name="Filtered Data")

        num_export = export_df.select_dtypes(include="number")
        if not num_export.empty:
            num_export.describe().round(2).to_excel(writer, sheet_name="Summary Stats")

        if cat_cols and num_cols:
            grp_report = (
                export_df.groupby(cat_cols[0])[num_cols]
                .agg(["sum", "mean", "count"])
                .round(2)
            )
            grp_report.to_excel(writer, sheet_name="Group Summary")

    st.download_button(
        label="⬇️ Download Full Report (Excel)",
        data=report_buf.getvalue(),
        file_name="brokerage_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
