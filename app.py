import streamlit as st
import pandas as pd
import re

import streamlit as st

# ------------------ LOGIN SYSTEM ------------------
APP_PASSWORD = "zatca2025"   # change to your internal password

def login_screen():
    st.title("🔐 ZATCA Reconciliation Tool Login")

    pwd = st.text_input("Enter Password", type="password")
    if st.button("Login"):
        if pwd == APP_PASSWORD:
            st.session_state["authenticated"] = True
        else:
            st.error("Incorrect password")

# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

# If not logged-in → show login screen only
if not st.session_state["authenticated"]:
    login_screen()
    st.stop()

# ------------------ END LOGIN SYSTEM ------------------


st.set_page_config(page_title="ZATCA vs DB Compare V5", layout="wide")
st.title("ZATCA vs DB Comparison — Version 5 (Normalized & Debuggable)")
st.write("Left: ZATCA file — Right: DB file. Use the debug invoice box to test specific invoice numbers.")

# ---------- User options ----------
KEEP_HYPHENS = st.checkbox("Keep hyphens when normalizing invoice IDs", value=False)
ROWS_PER_PAGE = st.number_input("Rows per page", min_value=25, max_value=1000, value=100, step=25)

# Debug target example input (user provided example)
debug_invoice = st.text_input("Debug invoice (paste an invoice to check), e.g. 50-2502559-INV", "")

# File uploads
col1, col2 = st.columns(2)
with col1:
    file_zatca = st.file_uploader("Upload ZATCA File (left)", type=["xlsx"], key="zatca")
with col2:
    file_db = st.file_uploader("Upload DB File (right)", type=["xlsx"], key="db")

# ---------- helper functions ----------
def detect_invoice_column(df):
    """Return the best column name candidate for invoice id."""
    candidates = [c for c in df.columns if any(k in c.lower() for k in ("invoice", "invno", "inv_no", "invoice_no", "invoiceid", "invoice_id", "id"))]
    if len(candidates) == 0:
        # fallback: first column that looks like an id or number
        return None
    # prefer exact matches if present
    for pref in ("invoice_id", "invoiceid", "invoice_no", "inv_no", "invoiceno", "invoiceno", "invoice"):
        for c in candidates:
            if pref in c.replace(" ", "").lower():
                return c
    # otherwise return the first candidate
    return candidates[0]

def normalize_inv(x, keep_hyphens=False):
    if pd.isna(x):
        return ""
    s = str(x).strip().upper()
    if keep_hyphens:
        # keep letters, digits, and hyphen
        s = re.sub(r'[^A-Z0-9\-]', '', s)
    else:
        # keep only letters+digits
        s = re.sub(r'[^A-Z0-9]', '', s)
    return s

def color_for_status(status):
    if status == "both":
        return "background-color: lightgreen;"
    if status == "only_z":
        return "background-color: #ffb3b3;"
    if status == "only_db":
        return "background-color: #b3d1ff;"
    return ""

def show_page_df(df, page, rows_per_page):
    total = len(df)
    start = (page - 1) * rows_per_page
    end = min(start + rows_per_page, total)
    sub = df.iloc[start:end].copy()
    st.write(f"Showing rows {start+1}-{end} of {total}")
    # use style per-page to color rows (safe because paginated)
    styled = sub.style.apply(lambda r: [color_for_status(r["status"])] * len(r), axis=1)
    st.dataframe(styled)

# ---------- main logic ----------
if file_zatca and file_db:
    try:
        df_z = pd.read_excel(file_zatca, engine="openpyxl")
        df_db = pd.read_excel(file_db, engine="openpyxl")
    except Exception as e:
        st.error(f"Error reading files: {e}")
        st.stop()

    # Detect invoice columns
    inv_z_col = detect_invoice_column(df_z)
    inv_db_col = detect_invoice_column(df_db)

    if not inv_z_col or not inv_db_col:
        st.error("Could not automatically detect invoice column(s). Please ensure each file has an invoice column with names like InvoiceNo, Invoice_Id, InvoiceNo, etc.")
        st.write("ZATCA columns:", list(df_z.columns))
        st.write("DB columns:", list(df_db.columns))
        st.stop()

    st.write(f"Detected ZATCA invoice column: **{inv_z_col}**")
    st.write(f"Detected DB invoice column: **{inv_db_col}**")

    # create normalized invoice columns
    df_z["_inv_raw"] = df_z[inv_z_col].astype(str)
    df_db["_inv_raw"] = df_db[inv_db_col].astype(str)

    df_z["_inv_norm"] = df_z["_inv_raw"].apply(lambda x: normalize_inv(x, KEEP_HYPHENS))
    df_db["_inv_norm"] = df_db["_inv_raw"].apply(lambda x: normalize_inv(x, KEEP_HYPHENS))

    # build sets
    set_z = set(df_z["_inv_norm"])
    set_db = set(df_db["_inv_norm"])

    both = set_z & set_db
    only_z = set_z - set_db
    only_db = set_db - set_z

    # annotate status for coloring
    df_z["status"] = df_z["_inv_norm"].apply(lambda x: "both" if x in both else ("only_z" if x in only_z else "unknown"))
    df_db["status"] = df_db["_inv_norm"].apply(lambda x: "both" if x in both else ("only_db" if x in only_db else "unknown"))

    # summary
    st.markdown("---")
    st.subheader("Summary")
    st.write(f"🟩 Matching (normalized): **{len(both)}**")
    st.write(f"🔴 In ZATCA only (normalized): **{len(only_z)}**")
    st.write(f"🔵 In DB only (normalized): **{len(only_db)}**")
    st.markdown("---")

    # DEBBUGING for user-provided invoice (like your example)
    if debug_invoice:
        dbg_norm = normalize_inv(debug_invoice, KEEP_HYPHENS)
        st.subheader("Debug Invoice Check")
        st.write(f"Original: `{debug_invoice}` → Normalized: `{dbg_norm}`")
        st.write("Present in normalized ZATCA set:", dbg_norm in set_z)
        st.write("Present in normalized DB set:", dbg_norm in set_db)
        st.write("Example raw matches in ZATCA (first 10):")
        st.write(df_z[df_z["_inv_norm"] == dbg_norm][[inv_z_col, "_inv_raw"]].head(10))
        st.write("Example raw matches in DB (first 10):")
        st.write(df_db[df_db["_inv_norm"] == dbg_norm][[inv_db_col, "_inv_raw"]].head(10))
        st.markdown("---")

    # Display side-by-side with pagination controls
    left_col, right_col = st.columns(2)

    # ZATCA side
    with left_col:
        st.subheader("📄 ZATCA (LEFT)")
        total_pages_z = max(1, (len(df_z) + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE)
        page_z = st.number_input("ZATCA page", min_value=1, max_value=total_pages_z, value=1, key="page_z")
        show_page_df(df_z[[inv_z_col, "_inv_raw", "_inv_norm", "status"]], page_z, ROWS_PER_PAGE)

    # DB side
    with right_col:
        st.subheader("📄 DB (RIGHT)")
        total_pages_db = max(1, (len(df_db) + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE)
        page_db = st.number_input("DB page", min_value=1, max_value=total_pages_db, value=1, key="page_db")
        show_page_df(df_db[[inv_db_col, "_inv_raw", "_inv_norm", "status"]], page_db, ROWS_PER_PAGE)

    # Export options: only export the mismatches if needed
    st.markdown("---")
    st.subheader("Export options")
    if st.button("Export mismatches to Excel (ZATCA_only, DB_only, Both)"):
        out = {}
        out["ZATCA_only"] = df_z[df_z["status"] == "only_z"].drop(columns=["status"])
        out["DB_only"] = df_db[df_db["status"] == "only_db"].drop(columns=["status"])
        out["Both"] = pd.DataFrame(sorted(list(both)), columns=["Normalized_Invoice"])
        fname = "zatca_recon_v5_mismatches.xlsx"
        with pd.ExcelWriter(fname) as writer:
            for sheet, d in out.items():
                # limit export size to avoid crashing if gigantic - write first 200k rows
                d.head(200000).to_excel(writer, sheet_name=sheet, index=False)
        with open(fname, "rb") as f:
            st.download_button("Download Excel", data=f.read(), file_name=fname, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

else:
    st.info("Upload both ZATCA and DB files to begin comparison.")
