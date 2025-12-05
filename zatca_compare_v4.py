import streamlit as st
import pandas as pd

st.set_page_config(page_title="ZATCA vs DB Compare V4", layout="wide")

st.title("🟩 ZATCA vs DB Comparison – Version 4 (Large File Optimized)")

file_zatca = st.file_uploader("Upload ZATCA File", type=["xlsx"])
file_db = st.file_uploader("Upload DB File", type=["xlsx"])

# Pagination settings
ROWS_PER_PAGE = 100

if file_zatca and file_db:

    df_z = pd.read_excel(file_zatca)
    df_db = pd.read_excel(file_db)

    # Detect invoice columns
    inv_z = [c for c in df_z.columns if "invoice" in c.lower() or "id" in c.lower()][0]
    inv_db = [c for c in df_db.columns if "invoice" in c.lower()][0]

    # Normalize
    df_z[inv_z] = df_z[inv_z].astype(str).str.strip()
    df_db[inv_db] = df_db[inv_db].astype(str).str.strip()

    set_z = set(df_z[inv_z])
    set_db = set(df_db[inv_db])

    both = set_z & set_db
    only_z = set_z - set_db
    only_db = set_db - set_z

    df_z["status"] = df_z[inv_z].apply(
        lambda x: "both" if x in both else ("only_z" if x in only_z else "unknown")
    )
    df_db["status"] = df_db[inv_db].apply(
        lambda x: "both" if x in both else ("only_db" if x in only_db else "unknown")
    )

    def color_row(row):
        if row["status"] == "both":
            return "background-color: lightgreen;"
        elif row["status"] == "only_z":
            return "background-color: #ffb3b3;"
        elif row["status"] == "only_db":
            return "background-color: #b3d1ff;"
        return ""

    st.subheader("📊 Summary")
    st.write(f"🟩 Match in both: **{len(both)}**")
    st.write(f"🔴 Only in ZATCA: **{len(only_z)}**")
    st.write(f"🔵 Only in DB: **{len(only_db)}**")

    st.write("---")

    col1, col2 = st.columns(2)

    # ------ LEFT PAGE: ZATCA ------
    with col1:
        st.subheader("📄 ZATCA File")

        total_pages_z = len(df_z) // ROWS_PER_PAGE + 1
        page_z = st.number_input(
            "ZATCA Page", min_value=1, max_value=total_pages_z, step=1
        )

        start = (page_z - 1) * ROWS_PER_PAGE
        end = start + ROWS_PER_PAGE

        st.write(f"Showing rows {start} to {end}")

        st.dataframe(
            df_z.iloc[start:end].style.apply(
                lambda row: [color_row(row)] * len(row), axis=1
            )
        )

    # ------ RIGHT PAGE: DB ------
    with col2:
        st.subheader("📄 DB File")

        total_pages_db = len(df_db) // ROWS_PER_PAGE + 1
        page_db = st.number_input(
            "DB Page", min_value=1, max_value=total_pages_db, step=1
        )

        start = (page_db - 1) * ROWS_PER_PAGE
        end = start + ROWS_PER_PAGE

        st.write(f"Showing rows {start} to {end}")

        st.dataframe(
            df_db.iloc[start:end].style.apply(
                lambda row: [color_row(row)] * len(row), axis=1
            )
        )
