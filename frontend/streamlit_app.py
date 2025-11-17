import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px


st.set_page_config(
    page_title="Carbon Footprint Estimator - Pro",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Poppins', sans-serif; }
body { background: radial-gradient(circle at 10% 20%, #0f2027 0%, #203a43 40%, #2c5364 90%); }
.card { background: rgba(255,255,255,0.055); padding: 22px; border-radius: 18px;
        border: 1px solid rgba(255,255,255,0.12); backdrop-filter: blur(12px); }
.stButton button { background: linear-gradient(135deg,#3B82F6, #9333EA); border-radius: 12px;
                   color: white; padding: 10px 20px; font-weight: 600; border: none; transition: 0.3s; }
.stButton button:hover { transform: scale(1.05); background: linear-gradient(135deg,#9333EA, #3B82F6); }
input, select, textarea, .stTextInput input, .stSelectbox div, .stNumberInput input {
    background: rgba(255,255,255,0.12) !important; color: white !important; border-radius: 10px !important;
    border: 1px solid rgba(255,255,255,0.2) !important;
}
[data-testid="stSidebar"] { background: rgba(0,0,0,0.35); backdrop-filter: blur(14px); }
</style>""", unsafe_allow_html=True)


BACKEND = st.sidebar.text_input("Backend URL", "http://127.0.0.1:5000")


st.sidebar.markdown("""
### 🌿 Carbon Pro Assistant
- Estimate CO₂ footprint  
- Smart suggestions  
- What-if simulation  
- History tracking  
""")


defaults = {
    "page": "login",
    "logged_in": False,
    "user_id": None,
    "name": "",
    "last_prediction": None,
    "last_payload": None,
    "last_pdf_url": None
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def api_post(path, payload):
    try:
        return requests.post(BACKEND.rstrip("/") + path, json=payload, timeout=15)
    except Exception as e:
        st.error(f"Backend not reachable: {e}")
        return None

def api_get(path):
    try:
        return requests.get(BACKEND.rstrip("/") + path, timeout=15)
    except:
        return None



def login_ui():
    st.markdown("<h1 style='text-align:center;color:white;'>🌍 Carbon Footprint Estimator</h1>", unsafe_allow_html=True)

    with st.form("login_form"):

        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        col1, col2 = st.columns(2)
        login_btn = col1.form_submit_button("Login")
        create_btn = col2.form_submit_button("Create an account")

    if create_btn:
        st.session_state.page = "register"
        st.rerun()

    if login_btn:
        r = api_post("/api/login", {"username": username, "password": password})

        if r is None:
            st.error("Backend unreachable.")
            return

        if r.status_code == 401:
            st.error("❌ Invalid username or password")
            return

        try:
            res = r.json()
        except:
            st.error("Invalid backend response.")
            return

        if res.get("success"):
            st.success("Login successful!")

            st.session_state.logged_in = True
            st.session_state.user_id = res["user_id"]
            st.session_state.name = res["name"]
            st.session_state.page = "dashboard"

            st.rerun()
        else:
            st.error(res.get("message", "Login failed"))




def register_ui():
    st.markdown("<h2 style='color:white;'>Create an account</h2>", unsafe_allow_html=True)

    username = st.text_input("New Username")
    password = st.text_input("New Password", type="password")
    display = st.text_input("Display Name")
    email = st.text_input("Email")

    if st.button("Register"):
        r = api_post("/api/register", {
            "username": username,
            "password": password,
            "display_name": display,
            "email": email
        })
        if not r: return

        try:
            res = r.json()
        except:
            st.error("Invalid backend response.")
            return

        if res.get("success"):
            st.success("Account created!")
            st.session_state.page = "login"
            st.rerun()
        else:
            st.error(res.get("message"))

    if st.button("Back to Login"):
        st.session_state.page = "login"
        st.rerun()



def dashboard_ui():

    st.markdown(f"<h2 style='color:white;'>Welcome, <span style='color:#93F9B9'>{st.session_state.name}</span></h2>",
                unsafe_allow_html=True)

    col_form, col_actions = st.columns([2,1])

  
    with col_form:
        st.markdown("<div class='card'>", unsafe_allow_html=True)

        with st.form("main"):
            c1, c2 = st.columns(2)
            with c1:
                body = st.selectbox("Body Type", ["underweight","normal","overweight","obese"])
                sex = st.selectbox("Sex", ["male","female"])
                diet = st.selectbox("Diet", ["veg","vegetarian","non-veg","omnivore","pescatarian"])
                shower = st.selectbox("How Often Shower", ["less frequently","daily","more frequently","twice a day","rarely"])
                heating = st.selectbox("Heating Energy Source", ["coal","natural gas","electricity","wood"])
                eff = st.selectbox("Energy efficiency", ["yes","sometimes","no"])

            with c2:
                transport = st.selectbox("Transport", ["public","private","walk_bicycle"])
                vehicle = st.text_input("Vehicle Type", "none")
                km = st.number_input("Vehicle Monthly Distance Km", value=100)
                grocery = st.number_input("Monthly Grocery Bill", value=200)
                air = st.selectbox("Frequency of Traveling by Air", ["never","rarely","sometimes","frequently"])
                social = st.selectbox("Social Activity", ["never","sometimes","often"])

            ws = st.selectbox("Waste Bag Size", ["small","medium","large"])
            wc = st.number_input("Waste Bag Weekly Count", value=2)
            cooking = st.multiselect("Cooking Appliances", ["Stove","Oven","Microwave","Grill","Airfryer"])
            recycling = st.multiselect("Recycling Materials", ["Paper","Plastic","Glass","Metal"])

            submit = st.form_submit_button("Estimate")

        st.markdown("</div>", unsafe_allow_html=True)

 
    with col_actions:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.subheader("Quick Actions")

        if st.button("Logout"):
            st.session_state.page = "login"
            st.session_state.logged_in = False
            st.session_state.user_id = None
            st.session_state.name = ""
            st.session_state.last_prediction = None
            st.session_state.last_payload = None
            st.session_state.last_pdf_url = None
            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

      
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.subheader("🔮 What-If Simulator")

        base_km = st.number_input("Base Distance (km)", value=100, key="whatif_base")
        reduce_pct = st.slider("Reduce by (%)", 0, 100, 20, key="whatif_reduce")

        if st.button("Run Scenario"):
            payload = {
                "base": {"Vehicle Monthly Distance Km": base_km},
                "scenarios": [
                    {"Vehicle Monthly Distance Km": base_km * (1 - reduce_pct/100)}
                ]
            }

            r = api_post("/api/what_if", payload)
            if r and r.status_code == 200:
                try:
                    data = r.json()
                    before = data["base"]
                    sc = data["scenarios"][0]

                    st.success("Scenario Calculated!")
                    st.write("### 🧪 What-If Result")
                    st.write(f"**Original CO₂:** {round(before,2)} kg/month")
                    st.write(f"**After Change:** {round(sc['after'],2)} kg/month")
                    st.write(f"**Reduction:** {round(sc['reduction'],2)} kg/month")

                except:
                    st.error("Invalid scenario response.")
            else:
                st.error("Scenario calculation failed.")

        st.markdown("</div>", unsafe_allow_html=True)

  
    if submit:

        payload = {
            "Body Type": body, "Sex": sex, "Diet": diet,
            "How Often Shower": shower, "Heating Energy Source": heating,
            "Energy efficiency": eff, "Transport": transport, "Vehicle Type": vehicle,
            "Vehicle Monthly Distance Km": km, "Monthly Grocery Bill": grocery,
            "Frequency of Traveling by Air": air, "Social Activity": social,
            "Waste Bag Size": ws, "Waste Bag Weekly Count": wc,
            "Cooking_With": cooking, "Recycling": recycling,
            "user_id": st.session_state.user_id
        }

        st.session_state.last_payload = payload

        with st.spinner("Calculating..."):
            r = api_post("/api/predict", payload)
            if not r:
                st.error("Prediction failed.")
                return
            res = r.json()

        st.session_state.last_prediction = res

        st.success("Calculation Complete")

        st.metric("📦 Monthly CO₂ (kg)", round(res["total_ml"],2))
        st.metric("🌱 Lifestyle Score", f"{res['score']} / 100")

        br = res["breakdown"]
        df = pd.DataFrame(list(br.items()), columns=["category","kg"])
        df = df[df["category"]!="total_estimate"]

        fig = px.pie(df, names="category", values="kg", title="Emission Breakdown")
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(color="white"))
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("💡 Suggestions")
        for s in res["suggestions"]:
            st.write("•", s)

        bench = api_post("/benchmark", {"total_ml": res["total_ml"]}).json()
        offset = api_post("/offset", {"total_ml": res["total_ml"]}).json()

        st.subheader("📊 Benchmark")
        st.write(f"🌍 Global Avg: {bench['global_avg']} kg")
        st.write(f"🇮🇳 India Avg: {bench['india_avg']} kg")
        st.write(f"📉 vs Global: {bench['vs_global_pct']}%")
        st.write(f"📉 vs India: {bench['vs_india_pct']}%")

        st.subheader("🌳 Offset Estimate")
        st.write(f"🌲 Trees Needed: {offset['trees_needed']}/year")
        st.write(f"💵 Offset Cost: ${offset['approx_cost_usd']} USD")

        
 
    st.markdown("<h3 style='color:white;'>📘 Your History</h3>", unsafe_allow_html=True)

    if st.session_state.user_id:
        h = api_get(f"/history/{st.session_state.user_id}")
        if h and h.status_code == 200:

            data = h.json()
            df = pd.DataFrame(data)

            if not df.empty:

                for idx, row in df.iterrows():
                    ts = row["timestamp"]
                    result = row["result_json"]

                    st.markdown(f"### 🕒 {ts}")

                    st.write("**Total CO₂:**", result.get("total_ml","N/A"))
                    st.write("**Lifestyle Score:**", result.get("score","N/A"))

                    st.write("**Breakdown:**")
                    for k,v in result.get("breakdown",{}).items():
                        st.write(f"- {k}: {v}")

                    st.write("**Suggestions:**")
                    for s in result.get("suggestions",[]):
                        st.write(f"- {s}")

                    pdf = result.get("pdf_path")
                    if pdf:
                        full_url = BACKEND.rstrip("/") + pdf
                        st.markdown(f"[📄 Open PDF]({full_url})")

                    st.markdown("---")


# -
if st.session_state.page == "login":
    login_ui()
elif st.session_state.page == "register":
    register_ui()
else:
    dashboard_ui()
