import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Gestionnaire de taches", page_icon="white_check_mark")
st.title("Mes taches")


def get_tasks():
    res = requests.get(f"{API_URL}/api/tasks", timeout=5)
    res.raise_for_status()
    return res.json()


def add_task(title: str):
    requests.post(f"{API_URL}/api/tasks", json={"title": title}, timeout=5)


def toggle_task(task_id: int, done: bool):
    requests.put(f"{API_URL}/api/tasks/{task_id}", json={"done": done}, timeout=5)


def delete_task(task_id: int):
    requests.delete(f"{API_URL}/api/tasks/{task_id}", timeout=5)


# Formulaire d'ajout
with st.form("add_form", clear_on_submit=True):
    new_title = st.text_input("Nouvelle tache")
    submitted = st.form_submit_button("Ajouter")
    if submitted and new_title.strip():
        add_task(new_title.strip())
        st.rerun()

# Liste des taches
try:
    tasks = get_tasks()
except Exception:
    st.error("Impossible de joindre l'API. Verifiez qu'elle est demarree.")
    tasks = []

for task in tasks:
    col_label, col_action = st.columns([0.85, 0.15])
    with col_label:
        checked = st.checkbox(task["title"], value=task["done"], key=f"task_{task['id']}")
        if checked != task["done"]:
            toggle_task(task["id"], checked)
            st.rerun()
    with col_action:
        if st.button("Supprimer", key=f"del_{task['id']}"):
            delete_task(task["id"])
            st.rerun()
