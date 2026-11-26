# Gestionnaire de tâches — Projet Docker

Application « Task Manager » composée de deux applications et d'une base de données, **conteneurisée avec Docker** et orchestrée avec **Docker Compose** (une configuration de développement, une de production).

- `api/` : une API REST en **FastAPI** (Python), connectée à **PostgreSQL**.
- `web/` : un frontend en **Streamlit** (Python) qui consomme l'API.
- une base de données **PostgreSQL**.

Le code applicatif n'a pas été modifié : le travail porte entièrement sur sa conteneurisation.

## Sommaire

1. [Architecture](#1-architecture)
2. [Structure du dépôt](#2-structure-du-dépôt)
3. [Prérequis et configuration](#3-prérequis-et-configuration)
4. [Lancer en développement](#4-lancer-en-développement)
5. [Lancer en production](#5-lancer-en-production)
6. [Persistance des données](#6-persistance-des-données)
7. [Choix de conception](#7-choix-de-conception)
8. [Livrables](#8-livrables)
9. [Annexe : lancer l'application sans Docker](#9-annexe--lancer-lapplication-sans-docker-compréhension)

---

## 1. Architecture

Le frontend Streamlit appelle l'API (routes préfixées par `/api`) depuis Python, côté serveur. L'API lit et écrit les tâches dans PostgreSQL. La table `tasks` est créée automatiquement au démarrage de l'API.

```
navigateur --> web (Streamlit :8501) --> api (FastAPI :8000) --> db (PostgreSQL :5432)
```

Les trois services partagent un réseau dédié (`task-net`) et se joignent par leur nom (`api`, `db`), jamais par `localhost`.

| Service | Port | Variables d'environnement lues |
|---|---|---|
| `web` | 8501 | `API_URL` |
| `api` | 8000 | `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` |
| `db` | 5432 | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` |

## 2. Structure du dépôt

```
.
├── api/
│   ├── Dockerfile            # stages : builder, dev, prod
│   ├── .dockerignore
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example          # variables pour un lancement local sans Docker
├── web/
│   ├── Dockerfile            # stages : builder, dev, prod
│   ├── .dockerignore
│   ├── app.py
│   └── requirements.txt
├── docker-compose.dev.yml
├── docker-compose.prod.yml
├── .env.example              # modèle de configuration (versionné)
├── .gitignore
├── NOTES.md
└── README.md
```

## 3. Prérequis et configuration

- Docker et Docker Compose (V2). Sous Windows, travailler dans WSL.
- Les ports **8501** (frontend), **8000** et **5432** (développement uniquement) doivent être libres.

Créer le fichier de configuration à partir du modèle :

```bash
cp .env.example .env
```

Variables : `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` et, en option, `WEB_PORT` (port public du frontend en production, 8501 par défaut).

> Le fichier `.env` contient la configuration réelle (mots de passe) : il n'est **jamais versionné** (voir `.gitignore`). Seul `.env.example` l'est, car il ne contient aucun secret.

## 4. Lancer en développement

```bash
docker compose -f docker-compose.dev.yml up --build
```

- Les images sont construites avec le stage `dev` des Dockerfiles.
- Le **code source est monté en volume** (`./api:/app`, `./web:/app`) : toute modification est prise en compte **à chaud**, sans reconstruire l'image (`uvicorn --reload` pour l'API, `--server.runOnSave=true` pour Streamlit).
- Les ports utiles sont exposés pour le débogage : frontend http://localhost:8501, API http://localhost:8000 (documentation interactive sur `/docs`), base `localhost:5432`.

Arrêter : `docker compose -f docker-compose.dev.yml down`

## 5. Lancer en production

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

- Les images sont construites avec le stage `prod` : pas de rechargement, utilisateur non-root, API avec plusieurs workers.
- **Aucun code n'est monté en volume** : il est figé dans l'image.
- **Seul le frontend est accessible** (http://localhost:8501). L'API et la base ne publient aucun port : elles ne sont joignables que par le réseau interne.
- Les services redémarrent automatiquement (`restart: unless-stopped`).

Vérifications :

```bash
docker compose -f docker-compose.prod.yml ps                       # seul « web » publie un port
curl -I http://localhost:8501                                       # le frontend répond (200)
curl http://localhost:8000/api/health                               # échoue : l'API n'est pas exposée
docker compose -f docker-compose.prod.yml exec web python -c \
  "import requests; print(requests.get('http://api:8000/api/health').text)"   # {"status":"ok"} via le réseau interne
```

Arrêter : `docker compose -f docker-compose.prod.yml down`

## 6. Persistance des données

Les données PostgreSQL sont stockées dans un **volume nommé** (`postgres_data`) : elles survivent à `docker compose down` puis `up`.

```bash
docker compose -f docker-compose.prod.yml down    # conteneurs supprimés, volume conservé
docker compose -f docker-compose.prod.yml up -d   # les tâches sont toujours là
```

`docker compose down -v` supprime aussi le volume, donc les données.

Le développement et la production ont chacun leur propre volume (projets Compose distincts).

## 7. Choix de conception

- **Un seul Dockerfile par service**, avec les stages `builder`, `dev` et `prod`, choisis par `target:` dans les fichiers Compose (ou `docker build --target`). Sans `--target`, un build produit l'image de production (dernier stage).
- **Multi-stage build** : les dépendances sont installées dans un environnement virtuel dans le stage `builder`, puis copiées dans une image `prod` neuve (`COPY --from=builder`). L'image finale ne contient aucun reste de la phase de build.
- **Images de base officielles et légères** : `python:3.12-slim` et `postgres:16-alpine`, avec des tags précis (jamais `latest`).
- **Cache des couches** : `requirements.txt` est copié et installé avant le code, pour que les dépendances ne soient pas réinstallées à chaque modification du code.
- **`.dockerignore` par service** : exclusion de l'environnement virtuel, du cache Python, des secrets et des fichiers inutiles.
- **Configuration par variables d'environnement uniquement** (`.env`), aucune valeur sensible dans les images ni dans Git. La même image fonctionne dans tous les environnements.
- **Sécurité** : utilisateur non-root dans les images de production ; l'API et la base ne sont jamais exposées en production.
- **Ordre de démarrage** : la base expose un `healthcheck` ; l'API attend qu'elle soit saine (`depends_on` avec `condition: service_healthy`).

## 8. Livrables

- [x] `api/Dockerfile`
- [x] `web/Dockerfile`
- [x] `api/.dockerignore` et `web/.dockerignore`
- [x] `docker-compose.dev.yml`
- [x] `docker-compose.prod.yml`

---

## 9. Annexe : lancer l'application sans Docker (compréhension)

Cette section décrit le lancement local de l'application, sans conteneuriser l'API ni le frontend. Elle a servi à comprendre le fonctionnement de l'application avant de la conteneuriser.

### 9.1 Préparer la base de données

Il n'est **pas nécessaire d'installer PostgreSQL**. Le plus simple est de lancer une base prête à l'emploi dans un conteneur :

```bash
docker run --name tasks-db \
  -e POSTGRES_DB=tasks \
  -e POSTGRES_USER=taskuser \
  -e POSTGRES_PASSWORD=taskpassword \
  -p 5432:5432 \
  -d postgres:16-alpine
```

Cette commande démarre un PostgreSQL accessible sur `localhost:5432`, avec la base `tasks` et l'utilisateur `taskuser` / `taskpassword` : exactement les valeurs attendues par défaut par l'API.

Commandes utiles ensuite :

- arrêter la base : `docker stop tasks-db`
- la relancer : `docker start tasks-db`
- la supprimer définitivement : `docker rm -f tasks-db`

> Si un PostgreSQL local est déjà installé, il peut être utilisé à la place : créer une base `tasks` et un utilisateur `taskuser` (mot de passe `taskpassword`), ou ajuster les variables d'environnement de l'API (voir `api/.env.example`).

### 9.2 Lancer l'API (FastAPI)

FastAPI est le framework qui définit l'API, mais il ne se lance pas tout seul : il est servi par **uvicorn**, un serveur web pour Python. La commande de base est `uvicorn main:app`, qui signifie « sers l'objet `app` défini dans le fichier `main.py` ».

Installer d'abord les dépendances :

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**En mode développement :**

```bash
uvicorn main:app --reload --port 8000
```

L'option `--reload` redémarre automatiquement le serveur dès que le code est modifié.

**En mode production :**

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

Ici, pas de `--reload`. `--host 0.0.0.0` rend l'API accessible au-delà de la machine locale, et `--workers 4` lance plusieurs processus pour traiter davantage de requêtes en parallèle.

Dans les deux cas, l'API démarre sur le port 8000 et crée la table `tasks` au démarrage. Vérifier que tout fonctionne :

- http://localhost:8000/api/health doit répondre `{"status":"ok"}`
- la documentation interactive est disponible sur http://localhost:8000/docs

### 9.3 Lancer le frontend (Streamlit)

Streamlit transforme un script Python en application web : la commande `streamlit run app.py` lance un petit serveur web (port 8501 par défaut) qui affiche l'interface.

Dans un autre terminal, installer les dépendances :

```bash
cd web
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**En mode développement :**

```bash
streamlit run app.py --server.runOnSave=true
```

L'option `--server.runOnSave=true` relance automatiquement l'application à chaque sauvegarde du fichier.

**En mode production :**

```bash
streamlit run app.py --server.headless=true
```

L'option `--server.headless=true` empêche Streamlit d'ouvrir un navigateur et de poser des questions au démarrage : c'est le comportement attendu sur un serveur.

Le frontend appelle l'API sur http://localhost:8000 par défaut. Pour pointer vers une autre adresse, définir la variable d'environnement `API_URL`.

### 9.4 Tester l'application

Ouvrir http://localhost:8501 : il est possible d'ajouter une tâche, de la cocher (en cliquant sur la case) et de la supprimer.

### 9.5 Nettoyer

Pour arrêter et supprimer la base de données :

```bash
docker rm -f tasks-db
```