"""Compare one day of your data with the official site."""
from query import connect

crop = input("Crop: ")
district = input("District: ")
day = input("Date (YYYY-MM-DD): ")
print(connect().execute("""
    SELECT market, variety, grade, min_price, max_price, modal_price
    FROM prices WHERE commodity ILIKE ? AND district ILIKE ?
      AND CAST(arrival_date AS DATE) = ?
""", [crop, district, day]).df().to_string(index=False))
