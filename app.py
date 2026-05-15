"""
app.py — Text-to-SQL AI · Streamlit Frontend
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Run:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import time

from groq_client import generate_sql
from schema_detector import get_schema_info, format_schema_for_prompt
from db_manager import init_sample_db, execute_query

# ─────────────────────────────────────────────
#  PAGE CONFIG  (must be first Streamlit call)
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Text → SQL AI",
    page_icon="🗄️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  GLOBAL CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=DM+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"]          { font-family: 'DM Sans', sans-serif; }
.block-container                    { padding: 2rem 2.5rem 4rem; max-width: 1100px; }

#MainMenu, footer, header           { visibility: hidden; }
.stDeployButton                     { display: none; }

[data-testid="stSidebar"]           { background: #0C0E14; border-right: 1px solid #1E2130; }
[data-testid="stSidebar"] *         { color: #C8D0E7 !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3        { color: #F0F4FF !important; }

.stTextInput input,
.stTextArea textarea,
.stSelectbox select                 {
    background: #0F1219 !important;
    border: 1px solid #262A3A !important;
    border-radius: 8px !important;
    color: #E2E8F0 !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 13px !important;
}
.stTextInput input:focus,
.stTextArea textarea:focus          { border-color: #4A7FD4 !important; box-shadow: 0 0 0 2px rgba(74,127,212,0.15) !important; }

.stButton > button {
    background: #181D2B;
    border: 1px solid #2A3050;
    border-radius: 8px;
    color: #A8B4D4;
    font-family: 'DM Sans', sans-serif;
    font-size: 13px;
    font-weight: 500;
    transition: all .18s;
    padding: 0.45rem 1.1rem;
}
.stButton > button:hover            { background: #1F2640; border-color: #4A7FD4; color: #E0EAFF; }

.stButton > button[kind="primary"]  {
    background: linear-gradient(135deg, #2D5BE3 0%, #1A3FA8 100%) !important;
    border: none !important; color: #fff !important; font-weight: 600 !important;
    box-shadow: 0 2px 12px rgba(45,91,227,.35) !important;
}
.stButton > button[kind="primary"]:hover {
    box-shadow: 0 4px 20px rgba(45,91,227,.5) !important;
    transform: translateY(-1px);
}

hr                                  { border-color: #1E2130 !important; margin: 1.2rem 0 !important; }
.stDataFrame                        { border: 1px solid #1E2130 !important; border-radius: 10px !important; overflow: hidden; }
.streamlit-expanderHeader           { background: #0F1219 !important; border: 1px solid #1E2130 !important; border-radius: 8px !important; }
.stAlert                            { border-radius: 8px !important; font-size: 13px !important; }

::-webkit-scrollbar                 { width: 5px; height: 5px; }
::-webkit-scrollbar-track           { background: #0C0E14; }
::-webkit-scrollbar-thumb           { background: #262A3A; border-radius: 3px; }

/* ── Custom classes ── */
.page-header { display:flex; align-items:center; gap:14px; padding:0 0 1.5rem; border-bottom:1px solid #1E2130; margin-bottom:2rem; }
.page-header-icon { width:48px; height:48px; background:linear-gradient(135deg,#2D5BE3,#7B4FD4); border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:22px; }
.page-header-title { font-size:26px; font-weight:700; color:#F0F4FF; margin:0; line-height:1.2; }
.page-header-sub   { font-size:13px; color:#5A6480; margin:2px 0 0; }

.stat-row  { display:flex; gap:12px; margin-bottom:1.5rem; }
.stat-card { flex:1; background:#0F1219; border:1px solid #1E2130; border-radius:10px; padding:14px 16px; text-align:center; }
.stat-card .stat-val { font-size:22px; font-weight:700; color:#F0F4FF; font-family:'IBM Plex Mono',monospace; }
.stat-card .stat-lbl { font-size:11px; color:#4A5578; text-transform:uppercase; letter-spacing:.7px; margin-top:3px; }

.section-label { font-size:10px; font-weight:600; letter-spacing:1.2px; text-transform:uppercase; color:#3A4460; margin-bottom:10px; }

.sql-card { background:#080A10; border:1px solid #1E2130; border-radius:12px; overflow:hidden; margin:1rem 0; }
.sql-card-header { display:flex; justify-content:space-between; align-items:center; padding:10px 16px; background:#0C0F18; border-bottom:1px solid #1E2130; }
.sql-card-label  { font-family:'IBM Plex Mono',monospace; font-size:11px; color:#4A7FD4; font-weight:600; }
.sql-card-meta   { font-family:'IBM Plex Mono',monospace; font-size:11px; color:#3A4460; }
.sql-body        { padding:16px 18px; font-family:'IBM Plex Mono',monospace; font-size:13px; color:#A8C7FF; line-height:1.8; white-space:pre-wrap; }
.kw  { color:#79C0FF; font-weight:600; }
.fn  { color:#D2A8FF; }
.str { color:#F8D38D; }
.num { color:#90E8A0; }
.cmt { color:#3A4460; font-style:italic; }

.explanation-box { display:flex; gap:10px; align-items:flex-start; background:#0C1420; border:1px solid #1A2A40; border-left:3px solid #2D5BE3; border-radius:8px; padding:12px 14px; font-size:13px; color:#7090C0; margin-top:10px; line-height:1.6; }

.result-badge { padding:3px 10px; border-radius:6px; font-size:11px; font-family:'IBM Plex Mono',monospace; font-weight:600; }
.badge-ok  { background:#0D2018; border:1px solid #1A5C30; color:#3FB950; }
.badge-err { background:#200D0D; border:1px solid #5C1A1A; color:#F85149; }
.badge-rows{ background:#0D1420; border:1px solid #1A305C; color:#4A9EFF; }

.db-pill { display:inline-flex; align-items:center; gap:6px; background:#0C1A0E; border:1px solid #1A3A20; border-radius:20px; padding:4px 12px; font-size:12px; font-family:'IBM Plex Mono',monospace; color:#3FB950; }
.db-dot  { width:7px; height:7px; background:#3FB950; border-radius:50%; box-shadow:0 0 6px #3FB950; }

.empty-state      { text-align:center; padding:3rem 2rem; }
.empty-state .icon{ font-size:48px; margin-bottom:12px; opacity:.4; }
.empty-state .msg { font-size:15px; color:#3A4460; }
.empty-state .sub { font-size:12px; color:#2A3050; margin-top:6px; }

.schema-table      { margin-bottom:14px; }
.schema-table-name { font-family:'IBM Plex Mono',monospace; font-size:12px; font-weight:600; color:#A57FFA; margin-bottom:6px; }
.schema-field      { display:flex; justify-content:space-between; align-items:center; padding:3px 6px; font-size:11px; font-family:'IBM Plex Mono',monospace; border-radius:4px; }
.field-nm          { color:#C0C8E0; }
.field-ty          { color:#F0883E; font-size:10px; }
.pk  { color:#3FB950; font-size:9px; border:1px solid #3FB950; border-radius:3px; padding:1px 4px; margin-left:4px; }
.fk  { color:#A57FFA; font-size:9px; border:1px solid #A57FFA; border-radius:3px; padding:1px 4px; margin-left:4px; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  SESSION STATE
# ─────────────────────────────────────────────
for k, v in {
    "history": [], "db_path": None, "db_type": None,
    "schema": {}, "last_sql": "", "query_count": 0,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ─────────────────────────────────────────────
#  CONSTANTS
# ─────────────────────────────────────────────
DB_OPTIONS = {
    "🎓  Student DB":  "student",
    "👔  Employee DB": "employee",
    "🛒  Orders DB":   "orders",
    "🏥  Hospital DB": "hospital",
}

QUICK_QUERIES = {
    "student":  ["Show all students with GPA above 3.5","Count students by major",
                  "Top 5 students by GPA","Average GPA per major","Students in CS major"],
    "employee": ["Employees with salary above 80000","Average salary by department",
                  "Top 3 highest paid employees","Employees hired after 2021","Total bonus per employee"],
    "orders":   ["Top 5 customers by total spend","All pending orders",
                  "Products with stock below 10","Revenue by product category","Most recent 5 orders"],
    "hospital": ["Patients with blood type O+","Count appointments by status",
                  "Most experienced doctors","Patients diagnosed with diabetes","Scheduled appointments"],
}

SQL_KEYWORDS = [
    "SELECT","FROM","WHERE","LEFT JOIN","RIGHT JOIN","INNER JOIN","JOIN",
    "ON","GROUP BY","ORDER BY","HAVING","LIMIT","OFFSET","DISTINCT",
    "COUNT","SUM","AVG","MAX","MIN","AS","AND","OR","NOT","IN",
    "LIKE","BETWEEN","IS NULL","IS NOT NULL","UNION","ALL","ASC","DESC",
]


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def highlight_sql(sql: str) -> str:
    import re
    s = sql.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    s = re.sub(r"'([^']*)'",  r"<span class='str'>'\1'</span>", s)
    s = re.sub(r"\b(\d+\.?\d*)\b", r"<span class='num'>\1</span>", s)
    s = re.sub(r"(--.+)",      r"<span class='cmt'>\1</span>", s)
    for kw in sorted(SQL_KEYWORDS, key=len, reverse=True):
        s = re.sub(rf"\b({re.escape(kw)})\b", r"<span class='kw'>\1</span>", s, flags=re.IGNORECASE)
    s = re.sub(r"\b([A-Z_]{2,})\s*\(", r"<span class='fn'>\1</span>(", s)
    return s


def render_schema_sidebar(schema: dict):
    for table, cols in schema.items():
        fields_html = "".join(
            f"<div class='schema-field'>"
            f"<span class='field-nm'>{c['name']}"
            f"{'<span class=\"pk\">PK</span>' if c['pk'] else ''}"
            f"{'<span class=\"fk\">FK</span>' if c['fk'] else ''}"
            f"</span><span class='field-ty'>{c['type']}</span></div>"
            for c in cols
        )
        st.markdown(
            f"<div class='schema-table'><div class='schema-table-name'>📋 {table}</div>{fields_html}</div>",
            unsafe_allow_html=True,
        )


# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding:8px 0 20px'>
      <div style='font-size:22px;font-weight:700;color:#F0F4FF;letter-spacing:-0.5px'>🗄️ SQL<span style='color:#2D5BE3'>·</span>ai</div>
      <div style='font-size:11px;color:#3A4460;font-family:"IBM Plex Mono",monospace;margin-top:2px'>Natural Language → SQL</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div class='section-label'>Groq API Key</div>", unsafe_allow_html=True)
    api_key = st.text_input("API Key", type="password", label_visibility="collapsed", placeholder="gsk_···")
    if api_key:
        st.markdown("<div style='font-size:12px;color:#3FB950;margin:-4px 0 8px'>✓ Key saved for this session</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='font-size:11px;color:#3A4460;margin:-4px 0 8px'>Free key → console.groq.com</div>", unsafe_allow_html=True)

    st.divider()

    st.markdown("<div class='section-label'>Database Preset</div>", unsafe_allow_html=True)
    db_choice = st.selectbox("DB", list(DB_OPTIONS.keys()), label_visibility="collapsed")

    if st.button("⚡  Load Database", use_container_width=True, type="primary"):
        chosen = DB_OPTIONS[db_choice]
        with st.spinner(f"Initialising {db_choice.strip()} …"):
            path = init_sample_db(chosen)
            st.session_state.db_path     = path
            st.session_state.db_type     = chosen
            st.session_state.schema      = get_schema_info(path)
            st.session_state.history     = []
            st.session_state.query_count = 0
        st.success("Database ready!")

    st.divider()
    st.markdown("<div class='section-label'>Or Upload Your Own</div>", unsafe_allow_html=True)
    uploaded = st.file_uploader("SQLite file", type=["db","sqlite","sqlite3"], label_visibility="collapsed")
    if uploaded:
        import tempfile
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        tmp.write(uploaded.read()); tmp.close()
        st.session_state.db_path  = tmp.name
        st.session_state.db_type  = "custom"
        st.session_state.schema   = get_schema_info(tmp.name)
        st.session_state.history  = []
        st.success(f"Loaded: {uploaded.name}")

    if st.session_state.schema:
        st.divider()
        st.markdown("<div class='section-label'>Live Schema</div>", unsafe_allow_html=True)
        render_schema_sidebar(st.session_state.schema)

    if st.session_state.history:
        st.divider()
        if st.button("🗑️  Clear history", use_container_width=True):
            st.session_state.history = []
            st.rerun()


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
st.markdown("""
<div class='page-header'>
  <div class='page-header-icon'>🔍</div>
  <div>
    <div class='page-header-title'>Text → SQL Converter</div>
    <div class='page-header-sub'>Ask your database anything — in plain English</div>
  </div>
</div>
""", unsafe_allow_html=True)

if not st.session_state.db_path:
    st.markdown("""
    <div class='empty-state'>
      <div class='icon'>🗄️</div>
      <div class='msg'>No database loaded yet</div>
      <div class='sub'>Pick a preset from the sidebar and click <b>Load Database</b></div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Stats ──
n_tables = len(st.session_state.schema)
n_cols   = sum(len(v) for v in st.session_state.schema.values())
db_label = (st.session_state.db_type or "").replace("_"," ").title()
st.markdown(f"""
<div class='stat-row'>
  <div class='stat-card'><div class='stat-val'>{n_tables}</div><div class='stat-lbl'>Tables</div></div>
  <div class='stat-card'><div class='stat-val'>{n_cols}</div><div class='stat-lbl'>Columns</div></div>
  <div class='stat-card'><div class='stat-val'>{st.session_state.query_count}</div><div class='stat-lbl'>Queries run</div></div>
  <div class='stat-card'><div class='stat-val' style='font-size:15px;padding-top:5px'>{db_label}</div><div class='stat-lbl'>Active DB</div></div>
</div>
<div style='margin-bottom:1.5rem'>
  <div class='db-pill'><div class='db-dot'></div>Connected · {n_tables} tables</div>
</div>
""", unsafe_allow_html=True)

# ── Quick-query chips (as real buttons) ──
st.markdown("<div class='section-label'>Quick queries</div>", unsafe_allow_html=True)
chips = QUICK_QUERIES.get(st.session_state.db_type, [])
chip_cols = st.columns(len(chips)) if chips else []
chip_clicked = ""
for col, chip in zip(chip_cols, chips):
    if col.button(chip, key=f"chip_{chip[:20]}"):
        chip_clicked = chip

st.divider()

# ── Query input ──
st.markdown("<div class='section-label'>Your question</div>", unsafe_allow_html=True)
user_q = st.text_area(
    "Question",
    value=chip_clicked,
    placeholder="e.g.  Show the top 5 students by GPA who are studying Computer Science",
    height=90,
    label_visibility="collapsed",
)

c1, c2, c3, _ = st.columns([2, 1.2, 1.2, 3])
with c1: go          = st.button("🚀  Generate SQL", type="primary", use_container_width=True)
with c2: auto_exec   = st.checkbox("Auto-execute", value=True)
with c3: show_prompt = st.checkbox("Show prompt",  value=False)


# ─────────────────────────────────────────────
#  GENERATE + EXECUTE
# ─────────────────────────────────────────────
if go and user_q.strip():

    if not api_key:
        st.error("🔑  Enter your Groq API key in the sidebar.")
        st.stop()

    schema_text = format_schema_for_prompt(st.session_state.schema)

    if show_prompt:
        with st.expander("📐 Schema sent to LLM"):
            st.code(schema_text, language="text")

    with st.spinner("🤖  Generating with LLaMA 3 …"):
        t0      = time.time()
        result  = generate_sql(api_key, user_q, schema_text)
        elapsed = round(time.time() - t0, 2)

    if result["error"]:
        st.markdown(f"""
        <div class='explanation-box' style='border-left-color:#F85149;background:#130A0A'>
          ⚠️&nbsp; <b>Error:</b> {result['error']}
        </div>""", unsafe_allow_html=True)
        st.stop()

    sql         = result["sql"]
    explanation = result["explanation"]
    model_used  = result["model"]
    st.session_state.last_sql     = sql
    st.session_state.query_count += 1

    # ── SQL display ──
    highlighted = highlight_sql(sql)
    st.markdown(f"""
    <div class='sql-card'>
      <div class='sql-card-header'>
        <div class='sql-card-label'>⬡ Generated SQL</div>
        <div class='sql-card-meta'>{model_used} · {elapsed}s</div>
      </div>
      <div class='sql-body'>{highlighted}</div>
    </div>
    """, unsafe_allow_html=True)

    if explanation:
        st.markdown(f"""
        <div class='explanation-box'>
          <span>💡</span>&nbsp;<span>{explanation}</span>
        </div>""", unsafe_allow_html=True)

    # Plain st.code for easy copying
    with st.expander("📋 Copy SQL"):
        st.code(sql, language="sql")

    # ── Execute ──
    if auto_exec:
        st.markdown("---")
        st.markdown("<div class='section-label'>Query results</div>", unsafe_allow_html=True)
        exec_res = execute_query(st.session_state.db_path, sql)

        if exec_res["error"]:
            st.markdown(f"<span class='result-badge badge-err'>✗ Error</span> &nbsp;<code style='font-size:12px;color:#8B2020'>{exec_res['error']}</code>",
                        unsafe_allow_html=True)
        else:
            df  = exec_res["dataframe"]
            n   = len(df)
            st.markdown(
                f"<div style='display:flex;gap:8px;margin-bottom:.8rem'>"
                f"<span class='result-badge badge-ok'>✓ Success</span>"
                f"<span class='result-badge badge-rows'>{n} row{'s' if n!=1 else ''}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if n == 0:
                st.info("Query ran successfully — no rows returned.")
            else:
                st.dataframe(df, use_container_width=True, height=min(320, 55+n*35))
                st.download_button(
                    "⬇️  Download CSV", df.to_csv(index=False).encode(),
                    "results.csv", "text/csv",
                )

    # ── Save history ──
    st.session_state.history.append({
        "question": user_q, "sql": sql,
        "explanation": explanation,
        "model": model_used, "elapsed": elapsed,
    })


# ── Manual execute ──
if st.session_state.last_sql and not auto_exec:
    st.divider()
    if st.button("▶️  Run last query", use_container_width=True):
        res = execute_query(st.session_state.db_path, st.session_state.last_sql)
        if res["error"]: st.error(res["error"])
        else: st.dataframe(res["dataframe"], use_container_width=True)


# ─────────────────────────────────────────────
#  QUERY HISTORY
# ─────────────────────────────────────────────
if st.session_state.history:
    st.divider()
    st.markdown("<div class='section-label'>Query history</div>", unsafe_allow_html=True)
    for i, item in enumerate(reversed(st.session_state.history[-8:])):
        idx = len(st.session_state.history) - i
        with st.expander(f"#{idx}  {item['question'][:72]}{'…' if len(item['question'])>72 else ''}"):
            ca, cb = st.columns([4, 1])
            with ca: st.code(item["sql"], language="sql")
            with cb:
                st.markdown(
                    f"<div style='font-size:11px;color:#3A4460;font-family:monospace;padding-top:6px'>"
                    f"{item['model']}<br><span style='color:#2A4060'>{item['elapsed']}s</span></div>",
                    unsafe_allow_html=True,
                )
            if item["explanation"]:
                st.caption(f"💡 {item['explanation']}")
            if st.button(f"Re-run #{idx}", key=f"rerun_{i}"):
                res = execute_query(st.session_state.db_path, item["sql"])
                if res["error"]: st.error(res["error"])
                else: st.dataframe(res["dataframe"], use_container_width=True)