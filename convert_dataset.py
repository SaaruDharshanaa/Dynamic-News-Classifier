import pandas as pd

# Reads Kaggle's downloaded JSON news file.
data = pd.read_json("News_Category_Dataset_v3.json", lines=True)

# Keeps useful columns and renames them for your web app.
output = data[["headline", "short_description", "category"]].rename(
    columns={
        "headline": "title",
        "short_description": "content",
        "category": "original_category",
    }
)

# Remove articles with no useful text.
output["content"] = output["content"].fillna("")
output = output[output["content"].str.strip() != ""]

# Use only 100 articles first for a smooth demo.
output.head(100).to_csv("news_for_testing.csv", index=False)

print("Done! Created news_for_testing.csv")