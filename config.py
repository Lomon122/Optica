import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def get_secret(key):
    """Lee de variables de entorno (.env) o de los secrets de Streamlit Cloud."""
    valor = os.getenv(key)
    if valor:
        return valor
    try:
        return st.secrets[key]
    except Exception:
        return None