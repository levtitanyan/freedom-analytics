# Brokerage Data Analyzer

An internal tool for uploading, exploring, analyzing, and exporting brokerage (or any tabular) data.

---

## Stack

**Python + Streamlit** — chosen because it lets you build a fully interactive data app in a single file with no frontend boilerplate. Plotly handles interactive charts; Pandas handles all data operations.

| Library | Role |
|---------|------|
| Streamlit | UI framework |
| Pandas | Data loading, filtering, aggregation |
| Plotly | Interactive charts |
| openpyxl | Reading Excel files |
| xlsxwriter | Writing Excel exports |

---

## Quick start

### 1. Clone / copy the project

```bash
cd Freedom_Broker_Task
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the app

```bash
streamlit run app.py
```

The app opens automatically at `http://localhost:8501`.

> The sample file `global_brokerage_dataset.xlsx` is loaded by default.  
> Use the sidebar to upload your own CSV or Excel file.

---

## What is implemented

| Feature | Details |
|---------|---------|
| **File upload** | CSV and Excel (.xlsx / .xls); sample dataset auto-loaded |
| **Overview tab** | Row/column count, missing values, duplicate rows, first 10 rows, per-column info (type, null %, unique count), full summary statistics |
| **Analytics tab** | Top / bottom N rows by any metric; group-by with bar chart (sum / mean / median / count / max / min); time-series chart with Day / Week / Month / Quarter resampling |
| **Filter & Sort tab** | Multi-select filters for all categorical columns (≤30 unique values); range sliders for all numeric columns; date-range picker for date columns; sort by any column asc/desc |
| **Insights tab** | 8 auto-generated insights: most volatile metric, best/worst trade, top region, most traded asset, buy vs sell breakdown, data completeness alert, time span, strong correlations; Pearson correlation heatmap |
| **Export tab** | Download filtered dataset as CSV; download filtered dataset as Excel; download full summary report (3-sheet Excel: filtered data + summary stats + group summary) |

---

## Limitations

- PDF export is not implemented — Excel multi-sheet report covers the same need more usefully for business users.
- Filters in the Filter & Sort tab do not propagate back to the Analytics charts (charts always use the full dataset). This is intentional to keep exploration non-destructive.
- Date parsing is automatic (column name must contain "date" or "time"). Non-standard date formats may require manual pre-processing.
- Large files (>200k rows) may feel slow due to Streamlit re-running the entire script on each interaction — pagination or chunked loading would be needed.

---

## What I would improve with more time

1. **Two-way filter sync** — apply the Filter & Sort filters to Analytics charts as well, so every view reflects the same slice of data.
2. **PDF report** — add a one-click PDF export with charts embedded using `reportlab` or `weasyprint`.
3. **AI-assisted insights** — pass summary stats to an LLM (Claude API) to generate natural-language commentary tailored to the dataset.
4. **Column-level profiling** — histogram and box-plot for each column, distribution tests, outlier flagging.
5. **Authentication** — add a simple login layer (e.g., `streamlit-authenticator`) before deploying internally.
6. **Persistent sessions** — save filter states and chart configs so users can share a link to a specific view.
