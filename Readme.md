
## Streamlit dashboard

The interactive dashboard is in `app.py` and reads the cleaned CSV files from the same folder. Install the dependencies and launch it from this project folder:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Use the sidebar to filter bookings by area, status, channel, and booking date. The dashboard includes booking KPIs, area and status charts, a monthly booking trend, payment totals by method, and a customer snapshot.
