import streamlit as st
import pandas as pd

st.set_page_config(page_title="ZATCA vs DB Compare V3", layout="wide")

st.title("🟩 ZATCA vs DB Comparison – Version 3 (Simple & Clean)")
st.write("This version compares records based ONLY on InvoiceNo (DB) and Invoice_Id (ZATCA).")

# Upload files
file_zatca = st.file_uploader("Upload ZATCA File", type=["xlsx"])
file_db = st.file_uploader("Upload DB Invoice File", type=["xlsx"])

def highlight_rows(row):
    color = row["_color"]
    return ["background-color: " + color] * len(row)

if file_zatca and file_db:

    df_z = pd.read_excel(file_zatca)
    df_db = pd.read_excel(file_db)

    # Detect columns dynamically
    inv_zatca = [c for c in df_z.columns if "invoice" in c.lower() or "id" in c.lower()][0]
    inv_db = [c for c in df_db.columns if "invoice" in c.lower()][0]

    # Normalize values
    df_z[inv_zatca] = df_z[inv_zatca].astype(str).str.strip()
    df_db[inv_db] = df_db[inv_db].astype(str).str.strip()

    # Add markers
    set_z = set(df_z[inv_zatca])
    set_db = set(df_db[inv_db])

    both = set_z & set_db
    only_z = set_z - set_db
    only_db = set_db - set_z

    # Color assignments
    df_z["_color"] = df_z[inv_zatca].apply(
        lambda x: "lightgreen" if x in both else ("#ffb3b3" if x in only_z else "white")
    )
    df_db["_color"] = df_db[inv_db].apply(
        lambda x: "lightgreen" if x in both else ("#b3d1ff" if x in only_db else "white")
    )

    # Display side by side
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📄 ZATCA File")
        st.dataframe(df_z.style.apply(highlight_rows, axis=1))

    with col2:
        st.subheader("📄 DB File")
        st.dataframe(df_db.style.apply(highlight_rows, axis=1))

    # Counts summary
    st.markdown("---")
    st.subheader("📊 Summary")
    st.write(f"🟩 Matching records: **{len(both)}**")
    st.write(f"🔴 In ZATCA but not in DB: **{len(only_z)}**")
    st.write(f"🔵 In DB but not in ZATCA: **{len(only_db)}**")
