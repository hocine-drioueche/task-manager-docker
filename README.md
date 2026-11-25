# Gestionnaire de taches — Projet Docker

Application "Task Manager" composee de deux applications et d'une base de donnees :

- `api/` : une API REST en **FastAPI** (Python), connectee a **PostgreSQL**.
- `web/` : un frontend en **Streamlit** (Python) qui consomme l'API.
- une base de donnees **PostgreSQL**.

## Architecture

Le frontend Streamlit appelle l'API (routes prefixees par `/api`) depuis Python.
L'API lit et ecrit les taches dans PostgreSQL. La table `tasks` est creee
automatiquement au demarrage de l'API.

```
[ web (Streamlit) ]  --HTTP /api-->  [ api (FastAPI) ]  -->  [ PostgreSQL ]
```

---

## 1. Preparer la base de donnees

Vous n'avez **pas besoin d'installer PostgreSQL**. Le plus simple est de lancer une
base de donnees prete a l'emploi dans un conteneur :

```bash
docker run --name tasks-db \
  -e POSTGRES_DB=tasks \
  -e POSTGRES_USER=taskuser \
  -e POSTGRES_PASSWORD=taskpassword \
  -p 5432:5432 \
  -d postgres:16-alpine
```

Cette commande demarre un PostgreSQL accessible sur `localhost:5432`, avec la base
`tasks` et l'utilisateur `taskuser` / `taskpassword` : exactement les valeurs
attendues par defaut par l'API.

Commandes utiles ensuite :

- arreter la base : `docker stop tasks-db`
- la relancer : `docker start tasks-db`
- la supprimer definitivement : `docker rm -f tasks-db`

> Si vous disposez deja d'un PostgreSQL local, vous pouvez l'utiliser a la place :
> creez une base `tasks` et un utilisateur `taskuser` (mot de passe `taskpassword`),
> ou ajustez les variables d'environnement de l'API (voir `api/.env.example`).

---

## 2. Lancer l'API (FastAPI)

FastAPI est le framework qui definit l'API, mais il ne se lance pas tout seul : il est
servi par **uvicorn**, un serveur web pour Python. La commande de base est
`uvicorn main:app`, qui signifie *"sers l'objet `app` defini dans le fichier
`main.py`"*.

Installez d'abord les dependances :

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**En mode developpement :**

```bash
uvicorn main:app --reload --port 8000
```

L'option `--reload` redemarre automatiquement le serveur des que vous modifiez le
code. C'est le mode a utiliser pour developper.

**En mode production :**

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

Ici, pas de `--reload`. `--host 0.0.0.0` rend l'API accessible au-dela de la machine
locale, et `--workers 4` lance plusieurs processus pour traiter davantage de requetes
en parallele.

Dans les deux cas, l'API demarre sur le port 8000 et cree la table `tasks` au
demarrage. Verifiez que tout fonctionne :

- http://localhost:8000/api/health doit repondre `{"status":"ok"}`
- la documentation interactive est disponible sur http://localhost:8000/docs

---

## 3. Lancer le frontend (Streamlit)

Streamlit transforme un script Python en application web : la commande
`streamlit run app.py` lance un petit serveur web (port 8501 par defaut) qui affiche
l'interface.

Dans un autre terminal, installez les dependances :

```bash
cd web
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**En mode developpement :**

```bash
streamlit run app.py --server.runOnSave=true
```

L'option `--server.runOnSave=true` relance automatiquement l'application a chaque
sauvegarde du fichier.

**En mode production :**

```bash
streamlit run app.py --server.headless=true
```

L'option `--server.headless=true` empeche Streamlit d'ouvrir un navigateur et de poser
des questions au demarrage : c'est le comportement attendu sur un serveur.

Le frontend appelle l'API sur http://localhost:8000 par defaut. Pour pointer vers une
autre adresse, definissez la variable d'environnement `API_URL`.

---

## 4. Tester l'application

Ouvrez http://localhost:8501 : vous pouvez ajouter une tache, la cocher (en cliquant
sur la case) et la supprimer.

## 5. Nettoyer

Pour arreter et supprimer la base de donnees :

```bash
docker rm -f tasks-db
```

---

## Votre mission

L'objectif est de **conteneuriser l'ensemble** (Dockerfiles + Docker Compose de
developpement et de production), **sans modifier le code applicatif**. Reportez-vous a
l'enonce du projet pour le detail des livrables et des contraintes.
