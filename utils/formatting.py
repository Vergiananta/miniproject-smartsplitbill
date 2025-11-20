import pandas as pd

def format_idr(x: float) -> str:
    s = f"{float(x):,.2f}"
    s = s.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"Rp {s}"

def to_float_series(s):
    return s.astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False).astype(float)

def safe_items_df(items):
    df = pd.DataFrame(items)
    if "name" not in df.columns:
        df["name"] = "Item"
    if "qty" not in df.columns:
        df["qty"] = 1.0
    if "unit_price" not in df.columns:
        if "price" in df.columns:
            try:
                df["unit_price"] = to_float_series(df["price"]) 
            except Exception:
                df["unit_price"] = 0.0
        else:
            df["unit_price"] = 0.0
    if "total_price" not in df.columns:
        if "line_total" in df.columns:
            try:
                df["total_price"] = to_float_series(df["line_total"]) 
            except Exception:
                df["total_price"] = df["unit_price"] * df["qty"]
        else:
            df["total_price"] = df["unit_price"] * df["qty"]
    return df