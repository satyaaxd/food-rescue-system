# Food Rescue System

A Flask prototype for recording surplus food donations, matching them against nearby NGOs and claiming donations. It uses SQLAlchemy with a local SQLite database.

## Run the API locally

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Flask Flask-SQLAlchemy
python app.py
```

The API routes are `POST /api/donate`, `GET /api/matches/<donation_id>` and `POST /api/claim`. Request fields and sample records are defined in [app.py](app.py).

The home route expects `templates/index.html`, which is missing from this snapshot. The API can be used locally without that page. Use sample data with the development server.
