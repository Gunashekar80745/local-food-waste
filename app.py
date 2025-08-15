
import sqlite3
import pandas as pd
import streamlit as st
from datetime import date

DB_PATH = "food_waste.db"

@st.cache_resource
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def run_query(q, params=None):
    conn = get_conn()
    cur = conn.cursor()
    if params:
        cur.execute(q, params)
    else:
        cur.execute(q)
    conn.commit()
    return cur

def read_df(q, params=None):
    conn = get_conn()
    return pd.read_sql_query(q, conn, params=params)

st.set_page_config(page_title="Local Food Wastage Management System", layout="wide")
st.title("🥗 Local Food Wastage Management System")

with st.sidebar:
    st.header("Filters")
    cities = read_df("SELECT DISTINCT City FROM providers WHERE City IS NOT NULL UNION SELECT DISTINCT Location AS City FROM food_listings WHERE Location IS NOT NULL ORDER BY City")["City"].tolist()
    city = st.selectbox("City", ["All"] + cities)
    provider_types = read_df("SELECT DISTINCT Provider_Type FROM food_listings WHERE Provider_Type IS NOT NULL ORDER BY 1")["Provider_Type"].tolist()
    provider_type = st.selectbox("Provider Type", ["All"] + provider_types)
    food_types = read_df("SELECT DISTINCT Food_Type FROM food_listings WHERE Food_Type IS NOT NULL ORDER BY 1")["Food_Type"].tolist()
    food_type = st.selectbox("Food Type", ["All"] + food_types)
    meal_types = read_df("SELECT DISTINCT Meal_Type FROM food_listings WHERE Meal_Type IS NOT NULL ORDER BY 1")["Meal_Type"].tolist()
    meal_type = st.selectbox("Meal Type", ["All"] + meal_types)

    st.markdown("---")
    st.caption("CRUD Operations")

    with st.expander("➕ Add Provider"):
        with st.form("add_provider"):
            ap_name = st.text_input("Name")
            ap_type = st.text_input("Type")
            ap_address = st.text_input("Address")
            ap_city = st.text_input("City")
            ap_contact = st.text_input("Contact")
            if st.form_submit_button("Add"):
                run_query("INSERT INTO providers (Name, Type, Address, City, Contact) VALUES (?,?,?,?,?)",
                          (ap_name, ap_type, ap_address, ap_city, ap_contact))
                st.success("Provider added.")

    with st.expander("➕ Add Receiver"):
        with st.form("add_receiver"):
            ar_name = st.text_input("Name ", key="rname")
            ar_type = st.text_input("Type ", key="rtype")
            ar_city = st.text_input("City ", key="rcity")
            ar_contact = st.text_input("Contact ", key="rcontact")
            if st.form_submit_button("Add Receiver"):
                run_query("INSERT INTO receivers (Name, Type, City, Contact) VALUES (?,?,?,?)",
                          (ar_name, ar_type, ar_city, ar_contact))
                st.success("Receiver added.")

    with st.expander("➕ Add Food Listing"):
        with st.form("add_food"):
            af_name = st.text_input("Food Name")
            af_qty = st.number_input("Quantity", min_value=0, step=1)
            af_exp = st.date_input("Expiry Date", value=date.today())
            af_provider_id = st.number_input("Provider_ID", min_value=1, step=1)
            af_provider_type = st.text_input("Provider Type")
            af_location = st.text_input("Location (City)")
            af_food_type = st.text_input("Food Type")
            af_meal_type = st.text_input("Meal Type")
            if st.form_submit_button("Add Listing"):
                run_query(
                    "INSERT INTO food_listings (Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type, Location, Food_Type, Meal_Type) VALUES (?,?,?,?,?,?,?,?)",
                    (af_name, int(af_qty), af_exp.strftime("%Y-%m-%d"), int(af_provider_id), af_provider_type, af_location, af_food_type, af_meal_type)
                )
                st.success("Food listing added.")

    with st.expander("➕ Add Claim"):
        with st.form("add_claim"):
            ac_food_id = st.number_input("Food_ID", min_value=1, step=1)
            ac_receiver_id = st.number_input("Receiver_ID", min_value=1, step=1)
            ac_status = st.selectbox("Status", ["Pending", "Completed", "Cancelled"])
            if st.form_submit_button("Add Claim"):
                run_query("INSERT INTO claims (Food_ID, Receiver_ID, Status, Timestamp) VALUES (?,?,?,datetime('now'))",
                          (int(ac_food_id), int(ac_receiver_id), ac_status))
                st.success("Claim added.")

# Build filter WHERE clause for food_listings
where = []
params = []
if city and city != "All":
    where.append("(Location = ? OR EXISTS (SELECT 1 FROM providers p WHERE p.Provider_ID = f.Provider_ID AND p.City = ?))")
    params += [city, city]
if provider_type and provider_type != "All":
    where.append("Provider_Type = ?")
    params.append(provider_type)
if food_type and food_type != "All":
    where.append("Food_Type = ?")
    params.append(food_type)
if meal_type and meal_type != "All":
    where.append("Meal_Type = ?")
    params.append(meal_type)

where_clause = "WHERE " + " AND ".join(where) if where else ""

# KPIs
kpi = read_df("SELECT COUNT(*) AS providers FROM providers")
kpi2 = read_df("SELECT COUNT(*) AS receivers FROM receivers")
kpi3 = read_df(f"SELECT COUNT(*) AS listings, COALESCE(SUM(Quantity),0) AS qty FROM food_listings f {where_clause}".format(where_clause=where_clause), params=params)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Providers", int(kpi['providers'][0]))
col2.metric("Receivers", int(kpi2['receivers'][0]))
col3.metric("Active Listings (filtered)", int(kpi3['listings'][0]))
col4.metric("Total Quantity (filtered)", int(kpi3['qty'][0]))

st.markdown("---")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📊 Dashboard", "🏪 Providers", "🤝 Receivers", "🍲 Food Listings", "🧾 Claims", "🧮 SQL Explorer"])

with tab1:
    st.subheader("Top Cities by Listings")
    df_city = read_df(f"SELECT Location AS City, COUNT(*) AS Listings, COALESCE(SUM(Quantity),0) AS Quantity FROM food_listings f {where_clause} GROUP BY Location ORDER BY Listings DESC LIMIT 10".format(where_clause=where_clause), params=params)
    st.dataframe(df_city, use_container_width=True)

    st.subheader("Most Common Food Types")
    df_ft = read_df(f"SELECT Food_Type, COUNT(*) AS Listings FROM food_listings f {where_clause} GROUP BY Food_Type ORDER BY Listings DESC LIMIT 10".format(where_clause=where_clause), params=params)
    st.dataframe(df_ft, use_container_width=True)

    st.subheader("Claim Status Distribution")
    df_status = read_df("""
        WITH counts AS (
          SELECT LOWER(Status) AS status, COUNT(*) AS cnt FROM claims GROUP BY LOWER(Status)
        ), total AS (SELECT SUM(cnt) AS tot FROM counts)
        SELECT status, cnt AS count, ROUND(100.0 * cnt / (SELECT tot FROM total), 2) AS pct
        FROM counts ORDER BY count DESC
    """)
    st.dataframe(df_status, use_container_width=True)

with tab2:
    st.subheader("Providers")
    st.dataframe(read_df("SELECT * FROM providers ORDER BY City, Name"), use_container_width=True)

with tab3:
    st.subheader("Receivers")
    st.dataframe(read_df("SELECT * FROM receivers ORDER BY City, Name"), use_container_width=True)

with tab4:
    st.subheader("Food Listings (Filtered)")
    df_food = read_df(f"SELECT * FROM food_listings f {where_clause} ORDER BY date(Expiry_Date) ASC".format(where_clause=where_clause), params=params)
    st.dataframe(df_food, use_container_width=True)

with tab5:
    st.subheader("Claims")
    st.dataframe(read_df("""
        SELECT c.*, f.Food_Name, r.Name AS Receiver_Name
        FROM claims c
        LEFT JOIN food_listings f ON f.Food_ID = c.Food_ID
        LEFT JOIN receivers r ON r.Receiver_ID = c.Receiver_ID
        ORDER BY datetime(Timestamp) DESC
    """), use_container_width=True)

with tab6:
    st.subheader("Predefined Analysis Queries")
    q_map = {
        1: "SELECT City, SUM(CASE tbl WHEN 'providers' THEN cnt ELSE 0 END) AS Providers, SUM(CASE tbl WHEN 'receivers' THEN cnt ELSE 0 END) AS Receivers FROM (SELECT City, COUNT(*) AS cnt, 'providers' AS tbl FROM providers GROUP BY City UNION ALL SELECT City, COUNT(*) AS cnt, 'receivers' AS tbl FROM receivers GROUP BY City) GROUP BY City ORDER BY City",
        2: "SELECT Provider_Type, SUM(Quantity) AS Total_Quantity FROM food_listings GROUP BY Provider_Type ORDER BY Total_Quantity DESC",
        3: "SELECT City, Name, Type, Contact FROM providers ORDER BY City, Name",
        4: "SELECT r.Receiver_ID, r.Name, r.Type, COUNT(c.Claim_ID) AS Total_Claims FROM receivers r LEFT JOIN claims c ON c.Receiver_ID = r.Receiver_ID GROUP BY r.Receiver_ID, r.Name, r.Type ORDER BY Total_Claims DESC, r.Name",
        5: "SELECT SUM(Quantity) AS Total_Quantity_Listed FROM food_listings",
        6: "SELECT Location AS City, COUNT(*) AS Listings FROM food_listings GROUP BY Location ORDER BY Listings DESC, City",
        7: "SELECT Food_Type, COUNT(*) AS Listings FROM food_listings GROUP BY Food_Type ORDER BY Listings DESC, Food_Type",
        8: "SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS Claims FROM food_listings f LEFT JOIN claims c ON c.Food_ID = f.Food_ID GROUP BY f.Food_ID, f.Food_Name ORDER BY Claims DESC, f.Food_ID",
        9: "SELECT p.Provider_ID, p.Name, COUNT(*) AS Completed_Claims FROM claims c JOIN food_listings f ON f.Food_ID = c.Food_ID JOIN providers p ON p.Provider_ID = f.Provider_ID WHERE LOWER(c.Status) = 'completed' GROUP BY p.Provider_ID, p.Name ORDER BY Completed_Claims DESC, p.Name",
        10:"WITH counts AS (SELECT LOWER(Status) AS status, COUNT(*) AS cnt FROM claims GROUP BY LOWER(Status)), total AS (SELECT SUM(cnt) AS tot FROM counts) SELECT status, cnt AS count, ROUND(100.0 * cnt / (SELECT tot FROM total), 2) AS pct FROM counts ORDER BY count DESC",
        11:"SELECT r.Receiver_ID, r.Name, ROUND(AVG(f.Quantity), 2) AS Avg_Quantity_of_Claimed_Items FROM receivers r JOIN claims c ON c.Receiver_ID = r.Receiver_ID JOIN food_listings f ON f.Food_ID = c.Food_ID GROUP BY r.Receiver_ID, r.Name ORDER BY Avg_Quantity_of_Claimed_Items DESC, r.Name",
        12:"SELECT f.Meal_Type, COUNT(*) AS Claim_Count FROM claims c JOIN food_listings f ON f.Food_ID = c.Food_ID GROUP BY f.Meal_Type ORDER BY Claim_Count DESC, f.Meal_Type",
        13:"SELECT p.Provider_ID, p.Name, SUM(f.Quantity) AS Total_Quantity_Donated FROM providers p JOIN food_listings f ON f.Provider_ID = p.Provider_ID GROUP BY p.Provider_ID, p.Name ORDER BY Total_Quantity_Donated DESC, p.Name",
        14:"WITH now AS (SELECT date('now') AS today) SELECT Location AS City, SUM(CASE WHEN date(Expiry_Date) < (SELECT today FROM now) THEN 1 ELSE 0 END) AS Expired_Listings, SUM(CASE WHEN date(Expiry_Date) >= (SELECT today FROM now) THEN 1 ELSE 0 END) AS Active_Listings FROM food_listings GROUP BY Location ORDER BY City",
        15:"WITH l AS (SELECT Provider_ID, COUNT(*) AS listings FROM food_listings GROUP BY Provider_ID), c AS (SELECT f.Provider_ID, COUNT(*) AS claims FROM claims c JOIN food_listings f ON f.Food_ID = c.Food_ID GROUP BY f.Provider_ID) SELECT p.Provider_ID, p.Name, COALESCE(l.listings,0) AS Listings, COALESCE(c.claims,0) AS Claims, ROUND(1.0 * COALESCE(c.claims,0) / NULLIF(l.listings,0), 3) AS Conversion_Rate FROM providers p LEFT JOIN l ON l.Provider_ID = p.Provider_ID LEFT JOIN c ON c.Provider_ID = p.Provider_ID ORDER BY Conversion_Rate DESC, Claims DESC, Listings DESC, p.Name",
        16:"SELECT date(Timestamp) AS Claim_Date, COUNT(*) AS Claims FROM claims GROUP BY date(Timestamp) ORDER BY Claim_Date"
    }
    q_id = st.selectbox("Choose a query", list(q_map.keys()), format_func=lambda i: f"Q{i}")
    if st.button("Run"):
        st.dataframe(read_df(q_map[q_id]), use_container_width=True)
        st.caption("Tip: Use sidebar filters elsewhere for filtered views. SQL Explorer queries are global.")

st.caption("Built with ❤️ using Streamlit + SQLite.")
