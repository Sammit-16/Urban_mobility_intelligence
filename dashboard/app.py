from io import BytesIO
import boto3
from botocore.exceptions import BotoCoreError, ClientError
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------- PAGE -----------------------------
st.set_page_config(page_title="Urban Mobility Intelligence", page_icon="U", layout="wide", initial_sidebar_state="expanded")

# Private S3 dashboard extract. Credentials are supplied through Streamlit Secrets.
S3_BUCKET = "urban-mobility-intelligence"
S3_KEY = (
    "gold/dashboard_export/"
    "part-00000-tid-3181926309738418286-d44af855-ebf1-4bb1-ba46-3e16276ce774-1295-1-c000.csv"
)
AWS_REGION = "ap-south-1"

VEHICLES = {"Cars": "avg_car", "Motorbikes": "avg_motorbike", "Buses": "avg_bus", "Trucks": "avg_truck"}
MAX_VEHICLES = {"Cars": "max_car", "Motorbikes": "max_motorbike", "Buses": "max_bus", "Trucks": "max_truck"}
REQUIRED = ["source_file", "Junction", "Camera", "Direction", "observations", *VEHICLES.values(), *MAX_VEHICLES.values()]
COLORS = {"Cars": "#5AA9E6", "Motorbikes": "#43C6AC", "Buses": "#A78BFA", "Trucks": "#F2B36D"}

# ----------------------------- STYLE ----------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:radial-gradient(circle at 80% 0%,#172b43 0%,transparent 34%),#080f1b;color:#e8eef7;}
[data-testid="stSidebar"] {background:#0d1929;border-right:1px solid #26384e;}
[data-testid="stSidebar"] .block-container {padding-top:2rem;}
.main .block-container {max-width:1500px;padding-top:2rem;padding-bottom:3rem;}
h1,h2,h3 {color:#f4f7fc!important;letter-spacing:-.4px;}
p,label,span {color:#b9c7d9;}
hr {border-color:#26384e;margin:1.5rem 0;}
[data-testid="stMetric"] {background:linear-gradient(145deg,#15263c,#101c2d);border:1px solid #2b4059;border-radius:15px;padding:20px;min-height:125px;transition:.2s;}
[data-testid="stMetric"]:hover {border-color:#5aa9e6;transform:translateY(-2px);}
[data-testid="stMetricLabel"] {color:#91a8c2!important;font-size:12px!important;}
[data-testid="stMetricValue"] {color:#f5f8fc!important;font-size:29px!important;font-weight:700!important;}
div[data-baseweb="select"]>div {background:#111f31;border-color:#344a63;border-radius:9px;}
.stButton>button,.stDownloadButton>button {border-radius:9px;font-weight:600;}
.stButton>button {background:#1c4264;color:white;border:1px solid #396b96;}
.stButton>button:hover {background:#28577f;color:white;border-color:#65afe5;}
.stDownloadButton>button {background:#173d35;color:#d8f5e8;border:1px solid #347d65;}
[data-testid="stDataFrame"] {border:1px solid #2a3d54;border-radius:10px;overflow:hidden;}
.hero {padding:30px;background:linear-gradient(110deg,#172f4a,#101d30 72%);border:1px solid #2d4967;border-radius:17px;margin-bottom:25px;}
.kicker {color:#76b7e8;font-size:10px;font-weight:700;letter-spacing:2.8px;text-transform:uppercase;margin-bottom:12px;}
.hero-title {font-size:34px;font-weight:800;color:#f5f8fc;line-height:1.2;margin-bottom:9px;}
.hero-sub {font-size:14px;color:#a9bdd3;}
.section {font-size:20px;font-weight:700;color:#edf4fc;margin:12px 0 14px;}
.note {background:#111f31;border:1px solid #293e56;padding:14px 17px;border-radius:10px;color:#a9bdd3;font-size:12px;}
.brand {font-size:18px;font-weight:800;letter-spacing:1.6px;color:#f2f6fb;}
.brand-sub {color:#8197b0;font-size:9px;letter-spacing:2.4px;margin-top:7px;}
.footer {text-align:center;color:#71869f;font-size:11px;border-top:1px solid #26364b;padding-top:22px;margin-top:42px;}
</style>
""", unsafe_allow_html=True)

CHART_LAYOUT = dict(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="DM Sans", color="#b9c7d9"), margin=dict(l=35,r=25,t=65,b=40),
                    hoverlabel=dict(bgcolor="#17283c",bordercolor="#4b7297",font=dict(color="white")))

@st.cache_data(ttl=600, show_spinner="Loading analytics from private Amazon S3...")
def load_data(bucket, key, region, access_key_id, secret_access_key):
    """Download the small dashboard CSV from private S3 and validate its schema."""
    session = boto3.session.Session(
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name=region,
    )
    s3 = session.client("s3")
    response = s3.get_object(Bucket=bucket, Key=key)
    csv_bytes = response["Body"].read()
    data = pd.read_csv(BytesIO(csv_bytes))
    data.columns = data.columns.astype(str).str.strip()

    missing = [c for c in REQUIRED if c not in data.columns]
    if missing:
        raise ValueError("CSV is missing required columns: " + ", ".join(missing))
    for c in ["source_file", "Junction", "Camera", "Direction"]:
        data[c] = data[c].astype("string").str.strip()
    for c in ["observations", *VEHICLES.values(), *MAX_VEHICLES.values()]:
        data[c] = pd.to_numeric(data[c], errors="coerce")
    data = data.dropna(subset=["Junction", "Camera", "Direction"]).copy()
    return data


try:
    aws_secrets = st.secrets["aws"]
    access_key_id = aws_secrets["access_key_id"]
    secret_access_key = aws_secrets["secret_access_key"]
except (KeyError, FileNotFoundError):
    st.error("AWS credentials are not configured. Add the [aws] secrets to Streamlit.")
    st.code(
        '[aws]\n'
        'access_key_id = "YOUR_ACCESS_KEY_ID"\n'
        'secret_access_key = "YOUR_SECRET_ACCESS_KEY"'
    )
    st.stop()

try:
    df = load_data(
        S3_BUCKET, S3_KEY, AWS_REGION, access_key_id, secret_access_key
    )
except ClientError as exc:
    error_code = exc.response.get("Error", {}).get("Code", "AWS_ERROR")
    st.error(f"Could not read the private S3 dashboard file ({error_code}).")
    st.info("Check the IAM policy, Streamlit Secrets, bucket region and S3 object key.")
    st.stop()
except (BotoCoreError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"Could not load dashboard data from S3: {exc}")
    st.stop()
except Exception as exc:
    st.error(f"Unexpected error while loading S3 dashboard data: {exc}")
    st.stop()

if df.empty:
    st.error("The S3 dashboard CSV contains no usable rows.")
    st.stop()

# ----------------------------- SIDEBAR --------------------------

def reset_filters():
    st.session_state["filter_junction"] = "All"
    st.session_state["filter_camera"] = "All"
    st.session_state["filter_direction"] = "All"
    st.session_state["filter_vehicles"] = list(VEHICLES.keys())

with st.sidebar:
    st.markdown('<div class="brand">URBAN MOBILITY</div><div class="brand-sub">TRAFFIC INTELLIGENCE PLATFORM</div>', unsafe_allow_html=True)
    st.divider()
    st.markdown("### FILTERS")
    junctions = sorted(df.Junction.dropna().unique().tolist())
    cameras = sorted(df.Camera.dropna().unique().tolist())
    directions = sorted(df.Direction.dropna().unique().tolist())
    
    sj = st.selectbox(
    "Junction",
    ["All"] + junctions,
    key="filter_junction"
    )

    sc = st.selectbox(
    "Camera",
    ["All"] + cameras,
    key="filter_camera"
    )

    sd = st.selectbox(
    "Direction",
    ["All"] + directions,
    key="filter_direction"
    )

    st.divider()

    st.markdown("### VEHICLE CATEGORIES")

    selected_vehicles = st.multiselect(
    "Include categories",
    list(VEHICLES),
    default=list(VEHICLES),
    key="filter_vehicles")

    st.divider()
    st.markdown("### DATA SOURCE")
    st.markdown('<div class="note"><b>Pune Traffic Dataset</b><br><br>Analytics: Databricks Gold Layer<br>Storage: Amazon S3<br>Processing: Apache Spark / Delta Lake<br>Interface: Streamlit + Plotly</div>', unsafe_allow_html=True)
    st.caption("Data source: private Amazon S3 · Gold dashboard export")
    st.caption("Metrics are observed snapshot statistics.")
    st.button(
    "Reset filters",
    width="stretch",
    on_click=reset_filters)

# ----------------------------- FILTERS --------------------------
filtered = df.copy()
if sj != "All": filtered = filtered[filtered.Junction == sj]
if sc != "All": filtered = filtered[filtered.Camera == sc]
if sd != "All": filtered = filtered[filtered.Direction == sd]
if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()
active = [v for v in selected_vehicles if VEHICLES[v] in filtered.columns]
if not active:
    st.warning("Choose at least one vehicle category in the sidebar.")
    st.stop()
metric_cols = [VEHICLES[v] for v in active]

# ----------------------------- HEADER / KPIS --------------------
st.markdown('<div class="hero"><div class="kicker">PUNE · URBAN TRAFFIC ANALYTICS</div><div class="hero-title">Urban Mobility Intelligence</div><div class="hero-sub">Traffic analytics and bottleneck discovery &nbsp;·&nbsp; Databricks Gold Analytics Layer</div></div>', unsafe_allow_html=True)
st.markdown('<div class="section">Platform Overview</div>', unsafe_allow_html=True)
k1,k2,k3,k4 = st.columns(4)
for col, label, value, help_text in [
    (k1,"Analytics Records",f"{len(filtered):,}","Filtered Gold analytics rows"),
    (k2,"Source Files",f"{filtered.source_file.nunique():,}","Recording files represented"),
    (k3,"Junctions",f"{filtered.Junction.nunique():,}","Selected intersections"),
    (k4,"Cameras",f"{filtered.Camera.nunique():,}","Selected camera units")]:
    with col: st.metric(label,value,help=help_text)
st.caption("Values describe observed vehicle snapshot statistics, not independently verified traffic-volume counts.")
st.divider()

t_overview,t_junction,t_direction,t_explorer = st.tabs(["Overview","Junction Analysis","Direction Analysis","Data Explorer"])

# ----------------------------- LONG DATA -----------------------
def to_long(frame, group_cols):
    long = frame[group_cols + metric_cols].melt(id_vars=group_cols, value_vars=metric_cols, var_name="Metric", value_name="Observed Snapshot")
    mapping = {VEHICLES[v]:v for v in active}
    long["Vehicle Category"] = long.Metric.map(mapping)
    return long.dropna(subset=["Observed Snapshot"])

# ----------------------------- OVERVIEW -------------------------
with t_overview:
    st.markdown('<div class="section">Vehicle Category Analysis</div>', unsafe_allow_html=True)
    chart_choices = ["Grouped Bar Chart", "Stacked Bar Chart", "Line Chart", "Area Chart", "Donut Chart", "Heatmap", "Box Plot", "Histogram", "Treemap"]
    chart_type = st.selectbox("Visualization style", chart_choices, index=0, key="overview_visualization")
    long = to_long(filtered, ["Junction","Camera","Direction","source_file"])
    junction_cat = long.groupby(["Junction","Vehicle Category"], as_index=False)["Observed Snapshot"].mean()
    overall_cat = long.groupby("Vehicle Category", as_index=False)["Observed Snapshot"].mean()

    if chart_type in ["Grouped Bar Chart", "Stacked Bar Chart"]:
        fig = px.bar(junction_cat, x="Junction", y="Observed Snapshot", color="Vehicle Category", barmode="group" if chart_type == "Grouped Bar Chart" else "stack", color_discrete_map=COLORS, title="Average Observed Snapshot by Junction")
    elif chart_type == "Line Chart":
        fig = px.line(junction_cat, x="Junction", y="Observed Snapshot", color="Vehicle Category", markers=True, color_discrete_map=COLORS, title="Vehicle Snapshot Comparison Across Junctions")
    elif chart_type == "Area Chart":
        fig = px.area(junction_cat, x="Junction", y="Observed Snapshot", color="Vehicle Category", color_discrete_map=COLORS, title="Vehicle Snapshot Profile by Junction")
    elif chart_type == "Donut Chart":
        fig = px.pie(overall_cat, names="Vehicle Category", values="Observed Snapshot", hole=.62, color="Vehicle Category", color_discrete_map=COLORS, title="Average Snapshot Mix by Vehicle Category")
        fig.update_traces(textposition="inside", textinfo="percent+label")
    elif chart_type == "Heatmap":
        pivot = junction_cat.pivot(index="Junction", columns="Vehicle Category", values="Observed Snapshot")
        fig = go.Figure(go.Heatmap(z=pivot.values, x=pivot.columns.tolist(), y=pivot.index.tolist(), colorscale="Tealgrn", colorbar=dict(title="Avg. snapshot")))
        fig.update_layout(title="Vehicle Snapshot Heatmap")
    elif chart_type == "Box Plot":
        fig = px.box(long, x="Vehicle Category", y="Observed Snapshot", color="Vehicle Category", color_discrete_map=COLORS, points="outliers", title="Distribution of Observed Snapshots")
    elif chart_type == "Histogram":
        fig = px.histogram(long, x="Observed Snapshot", color="Vehicle Category", barmode="overlay", opacity=.68, color_discrete_map=COLORS, title="Observed Snapshot Value Distribution")
    else:
        fig = px.treemap(junction_cat, path=["Junction","Vehicle Category"], values="Observed Snapshot", color="Vehicle Category", color_discrete_map=COLORS, title="Snapshot Breakdown by Junction and Category")
    fig.update_layout(**CHART_LAYOUT, height=470, xaxis_title=None, yaxis_title="Average observed snapshot")
    st.plotly_chart(fig, width="stretch", config={"displaylogo":False,"scrollZoom":True})
    st.markdown('<div class="note">Interpretation note: the CSV contains per-recording averages and maxima. The chart compares those observed snapshot metrics; it should not be interpreted as verified vehicle flow or congestion volume.</div>', unsafe_allow_html=True)
    st.markdown('<div class="section">Vehicle Snapshot Summary</div>', unsafe_allow_html=True)
    summary = filtered[metric_cols].mean().rename({VEHICLES[v]:v for v in active}).to_frame("Average snapshot").reset_index(names="Vehicle category")
    st.dataframe(summary.round(2), width="stretch", hide_index=True)

# ----------------------------- JUNCTION -------------------------
with t_junction:
    st.markdown('<div class="section">Junction Performance Analysis</div>', unsafe_allow_html=True)
    jdata = to_long(filtered, ["Junction"])
    jsummary = jdata.groupby(["Junction","Vehicle Category"],as_index=False)["Observed Snapshot"].mean()
    jchart = st.selectbox("Junction chart", ["Grouped Bar Chart","Stacked Bar Chart","Line Chart","Heatmap"], index=0, key="junction_chart")
    if jchart == "Heatmap":
        p = jsummary.pivot(index="Junction",columns="Vehicle Category",values="Observed Snapshot")
        fig = go.Figure(go.Heatmap(z=p.values,x=p.columns.tolist(),y=p.index.tolist(),colorscale="Tealgrn",colorbar=dict(title="Avg.")))
    elif jchart == "Line Chart":
        fig = px.line(jsummary,x="Junction",y="Observed Snapshot",color="Vehicle Category",markers=True,color_discrete_map=COLORS)
    else:
        fig = px.bar(jsummary,x="Junction",y="Observed Snapshot",color="Vehicle Category",barmode="group" if jchart=="Grouped Bar Chart" else "stack",color_discrete_map=COLORS)
    fig.update_layout(**CHART_LAYOUT,height=450,title="Junction-wise observed vehicle snapshots",yaxis_title="Average snapshot")
    st.plotly_chart(fig,width="stretch")
    st.markdown('<div class="section">Camera-level Comparison</div>', unsafe_allow_html=True)
    cdata = to_long(filtered,["Junction","Camera"])
    csummary = cdata.groupby(["Junction","Camera","Vehicle Category"],as_index=False)["Observed Snapshot"].mean()
    cfig = px.bar(csummary,x="Camera",y="Observed Snapshot",color="Vehicle Category",facet_col="Junction",barmode="group",color_discrete_map=COLORS)
    cfig.update_layout(**CHART_LAYOUT,height=440,title="Average snapshot by camera")
    cfig.for_each_annotation(lambda a:a.update(text=a.text.replace("Junction=","")))
    st.plotly_chart(cfig,width="stretch")
    st.dataframe(filtered.groupby(["Junction","Camera"],as_index=False)[metric_cols].mean().rename(columns={VEHICLES[v]:v for v in active}).round(2),width="stretch",hide_index=True)

# ----------------------------- DIRECTION -----------------------
with t_direction:
    st.markdown('<div class="section">Directional Snapshot Analysis</div>', unsafe_allow_html=True)
    ddata = to_long(filtered,["Direction"])
    dsummary = ddata.groupby(["Direction","Vehicle Category"],as_index=False)["Observed Snapshot"].mean()
    dchart = st.selectbox("Direction chart",["Grouped Bar Chart","Stacked Bar Chart","Line Chart","Donut Chart"],index=0,key="direction_chart")
    if dchart == "Donut Chart":
        fig = px.pie(dsummary,names="Direction",values="Observed Snapshot",color="Direction",hole=.55,title="Average snapshot by direction")
    elif dchart == "Line Chart":
        fig = px.line(dsummary,x="Direction",y="Observed Snapshot",color="Vehicle Category",markers=True,color_discrete_map=COLORS)
    else:
        fig = px.bar(dsummary,x="Direction",y="Observed Snapshot",color="Vehicle Category",barmode="group" if dchart=="Grouped Bar Chart" else "stack",color_discrete_map=COLORS)
    fig.update_layout(**CHART_LAYOUT,height=430,title="Direction-wise observed vehicle snapshots",yaxis_title="Average snapshot")
    st.plotly_chart(fig,width="stretch")
    st.markdown('<div class="section">Junction × Direction Heatmap</div>',unsafe_allow_html=True)
    heat_vehicle = st.selectbox("Vehicle category",active,key="direction_heat_vehicle")
    heat = filtered.pivot_table(index="Junction",columns="Direction",values=VEHICLES[heat_vehicle],aggfunc="mean")
    hfig = go.Figure(go.Heatmap(z=heat.values,x=heat.columns.tolist(),y=heat.index.tolist(),colorscale=[[0,"#14243a"],[.5,"#2877a8"],[1,"#54c6b1"]],colorbar=dict(title="Avg. snapshot")))
    hfig.update_layout(**CHART_LAYOUT,height=370,title=f"{heat_vehicle}: junction and direction comparison")
    st.plotly_chart(hfig,width="stretch")
    st.dataframe(filtered.groupby("Direction",as_index=False)[metric_cols].mean().rename(columns={VEHICLES[v]:v for v in active}).round(2),width="stretch",hide_index=True)

# ----------------------------- DATA EXPLORER --------------------
with t_explorer:
    st.markdown('<div class="section">Analytics Data Explorer</div>',unsafe_allow_html=True)
    search = st.text_input("Search source file, junction, camera or direction",placeholder="Type to filter records...")
    view = filtered.copy()
    if search.strip():
        mask = view[["source_file","Junction","Camera","Direction"]].astype(str).apply(lambda col:col.str.contains(search,case=False,na=False)).any(axis=1)
        view = view[mask]
    display = ["source_file","Junction","Camera","Direction","observations"] + [VEHICLES[v] for v in active] + [MAX_VEHICLES[v] for v in active]
    st.caption(f"{len(view):,} records match the current filters and search.")
    st.dataframe(view[display],width="stretch",hide_index=True,height=430)
    st.download_button("Download filtered analytics CSV",data=view[display].to_csv(index=False).encode("utf-8"),file_name="urban_mobility_filtered_analytics.csv",mime="text/csv")
    st.markdown('<div class="section">Source File Coverage</div>',unsafe_allow_html=True)
    coverage = filtered.groupby(["Junction","Camera"],as_index=False).agg(Source_Files=("source_file","nunique"),Analytics_Records=("source_file","size"),Total_Observations=("observations","sum"))
    st.dataframe(coverage,width="stretch",hide_index=True)

st.markdown('<div class="footer">URBAN MOBILITY INTELLIGENCE · TRAFFIC ANALYTICS PLATFORM<br><br>Built with Streamlit and Plotly · Analytics processed using Databricks Gold Layer</div>',unsafe_allow_html=True)
