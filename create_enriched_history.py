import pandas as pd

customer_id = "00000dbacae5abe5e23885899a1fa44253a17956c6d1c3d25f88aa139fdfc657"

data = [
(797065001, "Bugg blazer", "Blazer", "Garment Upper body", 2),
(568601006, "Mariette Blazer", "Blazer", "Garment Upper body", 2),
(607642008, "The Firm (1)", "Shirt", "Garment Upper body", 1),
(625548001, "BB Chris puff jkt TP", "Jacket", "Garment Upper body", 1),
(627759010, "FLORA parka", "Jacket", "Garment Upper body", 1),
(656719005, "Serpente HW slim trouser", "Trousers", "Garment Lower body", 1),
(694736004, "SKI GLOVE BASIC", "Gloves", "Accessories", 1),
(697138006, "Sophie jumpsuit", "Jumpsuit/Playsuit", "Garment Full body", 1),
(745232001, "Skirt Mini Stretch Edie", "Skirt", "Garment Lower body", 1),
(785186005, "Twist tee l/s top", "Top", "Garment Upper body", 1),
(785710001, "Malm", "Sweater", "Garment Upper body", 1),
(795440001, "Juan", "Vest top", "Garment Upper body", 1),
(812683013, "Notting Hill", "Dress", "Garment Full body", 1),
(841260003, "Jen tee", "T-shirt", "Garment Upper body", 1),
(859416011, "Sirap tee", "Sweater", "Garment Upper body", 1),
(887593002, "SPEED Panamera top", "Top", "Garment Upper body", 1),
(176209023, "Mr Harrington w/hood", "Hoodie", "Garment Upper body", 1),
(890498002, "Aruba denim jkt", "Jacket", "Garment Upper body", 1),
(568601043, "Mariette Blazer", "Blazer", "Garment Upper body", 1)
]

df = pd.DataFrame(data, columns=[
    "article_id", "prod_name", "product_type_name",
    "product_group_name", "purchase_count"
])

df.insert(0, "customer_id", customer_id)
df.to_csv("data/customer_history_enriched.csv", index=False)

print("Enriched customer history created!")
print("Rows:", len(df))
print(df[["product_type_name", "purchase_count"]].groupby(
    "product_type_name"
).sum().sort_values("purchase_count", ascending=False))
