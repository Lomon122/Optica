from datetime import datetime, date, time
import streamlit as st
from bson import ObjectId
from pymongo import MongoClient
from pymongo.server_api import ServerApi
from config import get_secret


@st.cache_resource
def get_db():
    client = MongoClient(
        get_secret("MONGO_URI"),
        server_api=ServerApi("1"),
        serverSelectionTimeoutMS=5000,
    )
    return client[get_secret("MONGO_DB") or "optica"]


def a_datetime(d: date) -> datetime:
    """Mongo guarda datetime, no date."""
    return datetime.combine(d, time.min)


# Colecciones: "examenes" y "armazones". Cada documento guarda el
# cliente_id que viene de la tabla clientes de Supabase.
def listar(coleccion, cliente_id):
    return list(get_db()[coleccion].find({"cliente_id": cliente_id}).sort("fecha", -1))


def insertar(coleccion, doc):
    doc["fecha"] = doc.get("fecha") or datetime.now()
    get_db()[coleccion].insert_one(doc)


def actualizar(coleccion, id_, datos):
    get_db()[coleccion].update_one({"_id": ObjectId(id_)}, {"$set": datos})


def eliminar(coleccion, id_):
    get_db()[coleccion].delete_one({"_id": ObjectId(id_)})


def eliminar_por_cliente(cliente_id):
    for col in ("examenes", "armazones"):
        get_db()[col].delete_many({"cliente_id": cliente_id})