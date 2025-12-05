import streamlit as st
import pandas as pd

st.set_page_config(page_title="ZATCA Invoice Comparison Tool V2", layout="wide")

st.title("📊 ZATCA Invoice Comparison Tool – Version 2")
st.write("Upload your DB Invoice File and ZATCA Monthly File to compare mismatches.")

# Upload files
file1 = st.file_uploader("Upload DB Invoice File", type=["xlsx"])
file2 = st.file_uploader("Upload ZATCA File", type=["xlsx"])

# Safe column detection function
def detect_column(df, keywords):
    for col in df.columns:
        if any(k.lower() in col.lower() for k in keywords):
            return col
    return None

if file1 and file2:
    df1 = pd.read_excel(file1)
    df2 = pd.read_excel(file2)

    st.success("Files uploaded successfully!")

    # Detect invoice number columns
    inv_db = detect_column(df1, ["invoice", "invno", "inv_no"])
    inv_zatca = detect_column(df2, ["invoice", "inv", "ref"])

    if not inv_db or not inv_zatca:
        st.error("❌ Invoice number column not found in one of the files.")
        st.stop()

    # Normalize invoice numbers
    df1[inv_db] = df1[inv_db].astype(str).str.strip()
    df2[inv_zatca] = df2[inv_zatca].astype(str).str.strip()

    # VAT column detection
    vat_db = detect_column(df1, ["vat", "tax"])
    vat_zatca = detect_column(df2, ["vat", "tax"])

    # Amount column detection
    amt_db = detect_column(df1, ["amount", "total", "taxable"])
    amt_zatca = detect_column(df2, ["amount", "total", "taxable"])

    # Merge files
    merged = df1.merge(df2, left_on=inv_db, right_on=inv_zatca, how="outer", suffixes=("_DB", "_ZATCA"))

    # Find missing entries
    missing_in_zatca = merged[(merged[inv_db].notna()) & (merged[inv_zatca].isna())]
    missing_in_db = merged[(merged[inv_db].isna()) & (merged[inv_zatca].notna())]

    # VAT mismatch handling
    vat_mismatch = pd.DataFrame()

    if vat_db and vat_zatca:
        col_db = f"{vat_db}_DB"
        col_zatca = f"{vat_zatca}_ZATCA"

        st.write(f"Detected VAT Column (DB): **{col_db}**")
        st.write(f"Detected VAT Column (ZATCA): **{col_zatca}**")

        if col_db in merged.columns and col_zatca in merged.columns:
            vat_mismatch = merged[merged[col_db] != merged[col_zatca]]
        else:
            st.warning("⚠ VAT comparison skipped because VAT columns were not found after merging.")
    else:
        st.warning("⚠ VAT columns could not be detected in one or both files.")


    # Amount mismatch
    if amt_db and amt_zatca:
        amount_mismatch = merged[merged[f"{amt_db}_DB"] != merged[f"{amt_zatca}_ZATCA"]]
    else:
        amount_mismatch = pd.DataFrame()

    # Duplicates in ZATCA file
    duplicates = df2[df2[inv_zatca].duplicated(keep=False)]

    st.header("📑 Comparison Results")

    st.subheader("1️⃣ Missing in ZATCA")
    st.dataframe(missing_in_zatca)

    st.subheader("2️⃣ Missing in DB")
    st.dataframe(missing_in_db)

    st.subheader("3️⃣ VAT Mismatch")
    st.dataframe(vat_mismatch)

    st.subheader("4️⃣ Amount Mismatch")
    st.dataframe(amount_mismatch)

    st.subheader("5️⃣ Duplicate Submissions in ZATCA File")
    st.dataframe(duplicates)

    # Export all results
    output = {
        "Missing_in_ZATCA": missing_in_zatca,
        "Missing_in_DB": missing_in_db,
        "VAT_Mismatch": vat_mismatch,
        "Amount_Mismatch": amount_mismatch,
        "Duplicate_Submissions": duplicates,
    }

    if st.button("Download Results as Excel"):
        with pd.ExcelWriter("ZATCA_Reconciliation_V2.xlsx") as writer:
            for sheet, data in output.items():
                data.to_excel(writer, sheet_name=sheet, index=False)

        st.download_button(
            label="Click to Download File",
            data=open("ZATCA_Reconciliation_V2.xlsx", "rb").read(),
            file_name="ZATCA_Reconciliation_V2.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )