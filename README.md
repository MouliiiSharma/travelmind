# 🌍 TravelMind

An AI-powered group trip planning copilot built with Streamlit.

Members share their travel tastes, the app picks a fair destination, builds a route-optimized
itinerary, splits expenses, reads uploaded bookings, and answers questions about the trip.

## Features
- **Decision AI**: hybrid fairness + cosine-similarity destination ranking, K-Means traveller personas, Gemini conflict analysis
- **Trip Planner**: day clustering, opening-hour and crowd aware routing (Haversine), Gemini write-up with RAG
- **Expenses**: Splitwise-style balances, minimal settlements, Random Forest budget prediction and forecasting
- **Documents**: PDF / image (Gemini Vision) / text ingestion with hybrid RAG (FAISS + per-group embeddings)
- **AI Assistant**: trip-aware chat grounded in itinerary, documents and expenses
- Light and dark themes

## Run locally
```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt
cp .env.example .env                                 # then add your GEMINI_API_KEY
streamlit run app.py
```

## Deploy (Streamlit Community Cloud)
1. Push this repo to GitHub.
2. On https://share.streamlit.io choose **New app**, pick the repo, branch `main`, main file `app.py`.
3. In **Advanced settings → Secrets** add: `GEMINI_API_KEY = "your key"`.
4. Deploy. A demo group is seeded automatically on first start.

> The SQLite database is ephemeral on Streamlit Cloud; data resets when the app restarts.

## Layout
`app.py` navigation shell · `home.py` landing page · `pages/` UI · `agents/` multi-agent logic ·
`models/` recommender, clustering, route optimizer · `ml/` budget models · `rag/` knowledge base ·
`database/` SQLAlchemy models and demo seed
