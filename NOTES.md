# Notes : lancement local (sans Docker)

## Architecture
web (Streamlit :8501) --HTTP /api--> api (FastAPI :8000) --SQL--> db (PostgreSQL :5432)

## Services
| Service | Port | Variables | Dev | Prod |
|---|---|---|---|---|
| web | 8501 | API_URL | streamlit run app.py --server.runOnSave=true | streamlit run app.py --server.headless=true |
| api | 8000 | DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME | uvicorn main:app --reload --port 8000 | uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 |
| db | 5432 | POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD | image postgres:16-alpine | idem |

## À retenir pour Docker
- API_URL = http://api:8000 et DB_HOST = db (noms de services, pas localhost)
- Le frontend appelle l'API côté serveur : en prod, seul le frontend est exposé
- --host 0.0.0.0 obligatoire dans un conteneur
- Ordre de démarrage : db, puis api, puis web