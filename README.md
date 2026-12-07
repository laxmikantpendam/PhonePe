# PhonePe Pulse Dashboard (Streamlit)

Interactive dashboard for the Labmentix PhonePe Pulse project (Power BI version is the main deliverable).
Author: Laxmikant Mahadeo Pendam

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

Files: app.py, requirements.txt, india_states.geojson (simplified state shapes), data/ (6 CSV files; the app uses 4).
Dropdowns (10): Year, Quarter, State, District, Transaction Type, Device Brand, Metric, Top N, Growth Type, District View.
Notes: device brand data ends at 2022 Q1; registered users are cumulative, so the latest quarter is used.
