# Agri Web Analytics Dashboard

This project is a privacy-safe dashboard prototype for an agricultural website analytics request.
It does not use the client's ZIP contents, source code, `.env`, Git history, images, or user records.

## What It Measures

- Visits per website page
- Interactions per page
- Unique anonymous users
- Successful image diagnosis rate

## Data Privacy Position

The included data is synthetic and modeled after public web analytics event structures such as GA4-style page and event logs. It intentionally excludes:

- Real customer records
- IP addresses
- Emails or phone numbers
- Device identifiers
- Real uploaded images
- Client secrets, tokens, or environment variables

The original ZIP should be treated as sensitive because it includes source code, a `.git` directory, and a `.env` file. Those should not be published or reused in a public portfolio without explicit permission.

## Files

- `scripts/generate_dashboard.py`: creates synthetic analytics data and the dashboard.
- `data/web_events_synthetic.csv`: anonymous event-level web analytics sample.
- `data/image_diagnosis_synthetic.csv`: anonymous image diagnosis sample.
- `data/dashboard_summary.json`: dashboard-ready aggregates.
- `dashboard/index.html`: standalone interactive dashboard.

## Rebuild

From the project folder:

```powershell
python scripts/generate_dashboard.py
```

Then open:

```text
dashboard/index.html
```

## Metric Definitions

- Visits: count of `page_view` events.
- Interactions: count of all non-`page_view` events.
- Unique users: count of distinct `anonymous_user_id` values.
- Image diagnosis success rate: successful diagnoses divided by total diagnoses.
