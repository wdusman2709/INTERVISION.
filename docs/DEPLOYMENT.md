# Deployment
1. Python 3.10+, `pip install -r requirements.txt`, `python database/seed.py`.
2. Provide `GEMINI_API_KEY` through the host's secret store. Never commit `.env` or `secrets.toml`.
3. Persist `data/` (or `INTERVISION_DATA_DIR`) on durable storage; schedule `python scripts/backup_database.py`.
4. Serve behind HTTPS (reverse proxy). `python -m streamlit run app.py --server.address 0.0.0.0`.
5. Optional API: see README. Run `python scripts/health_check.py` after deployment.
SQLite suits a single instance; move to a server database before running multiple app replicas.
