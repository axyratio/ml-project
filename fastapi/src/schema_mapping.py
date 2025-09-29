import pandas as pd
from rapidfuzz.distance import Levenshtein

schema_dict = {
    "date": ["date", "day", "time", "orderdate", "order_date"],
    "product_id": ["รหัสสินค้า", "itemcode", "sku", "product", "productid"],
    "quantity_sales": ["ยอดขาย", "qtysold", "quantitysold", "จำนวนขาย", "sold", "sales",
                       "productsales", "quantitysales", "qtysales", "salesamount", "soldamount"],
    "quantity_ordered": ["quantityordered", "quantity_ordered"],
    "category": ["productcategory", "category", "productcategoryname"],
    "price_each": ["priceeach", "costeach", "pricetotal"],
    "order_id": ["orderid", "order_id"]
}

def normalize_string(s: str) -> str:
    return s.lower().replace(" ", "").replace("_", "").replace("-", "")

def normalized_distance(a, b):
    a_norm, b_norm = normalize_string(a), normalize_string(b)
    dist = Levenshtein.distance(a_norm, b_norm)
    return dist / max(len(a_norm), len(b_norm))

def map_columns(df, threshold=0.4):
    rename_dict = {}
    for col in df.columns:
        best_schema, min_dist = None, float("inf")
        for schema, synonyms in schema_dict.items():
            for syn in synonyms:
                dist = normalized_distance(col, syn)
                if dist < min_dist:
                    min_dist, best_schema = dist, schema
        if best_schema and min_dist <= threshold:
            rename_dict[col] = best_schema
    return df.rename(columns=rename_dict)


# df = pd.read_csv("../data/Sales Data Analysis.csv")

# # map ให้คอลัมน์ตรง schema
# df_mapped = map_columns(df)

# print("Original columns:", df.columns.tolist())
# print("Mapped columns:", df_mapped.columns.tolist())
