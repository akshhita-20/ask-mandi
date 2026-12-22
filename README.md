# Ask Mandi 🌾

Explore and question Madhya Pradesh mandi (wholesale market) crop prices in plain English.

**Live app:** https://ask-mandi-eh8zabkjo8actm7yf3sbvn.streamlit.app/

## What it does
- **Trend:** typical price, lowest and highest day, and the change against the previous 7 days
- **Markets:** which markets paid the most recently
- **Best month:** which month had the highest typical price in the selected period
- **Compare:** up to four districts or crops on one chart, with a warning when data is thin
- **Ask a question:** type something like *"median wheat price in Indore last month"*
  - understands "last month", "yesterday", month names and exact dates
  - accepts common Hindi crop names (gehu, pyaz, aloo)
  - suggests corrections for misspelled crops and districts ("Did you mean Wheat?")
  - shows the SQL it ran, charts the result and lets you download it as CSV
- **About:** data source, coverage by district and known limitations

## How it works
1. Your question and the table's column names go to Google Gemini, which writes a DuckDB SQL query.
2. A safety check allows only a single `SELECT`, and DuckDB's file and network access is switched off.
3. The query runs on a cleaned Parquet file. If it fails or returns nothing, the AI gets the error and tries once more.
4. Answers are cached, so changing a filter doesn't call the AI again.

Stack: Python, Streamlit, DuckDB, pandas, Google Gemini API.

## Results
Tested on 30 questions (counts, maximums, medians, rankings and last-month queries). Correct answers were
generated with SQL written from the same data by `make_tests.py`.

| Measure | Result |
|---|---|
| Correct answers | **29 / 30 (97%)** |
| Average response time | **6.4 s** |
| Median response time | **5.7 s** |

The questions come from templates, so this shows reliability on common question types. It is not a
guarantee for every possible question.

## Data
Agmarknet daily mandi prices (Government of India), taken from a Kaggle copy and filtered to Madhya
Pradesh. Prices are in ₹ per quintal (100 kg). The date range is shown on the app's **About** page.
Checked against the official site for sample crop, market and date combinations.

## Run it yourself
```
pip install -r requirements.txt
```
Create a `.env` file containing `GEMINI_API_KEY=your-key`, then:
```
streamlit run app.py
```

To rebuild the data from a Kaggle CSV in `data/`, run `python clean_kaggle.py`.
To run the accuracy test: `python make_tests.py` then `python test_accuracy.py`.

## Limitations
- Prices come from a third-party copy of the data and from markets that chose to report.
- Different varieties and grades are combined into one median.
- "Today" and "last month" count from the newest date in the data, not the calendar.
- The AI can still misread an unusual question. The SQL is shown so you can check it.