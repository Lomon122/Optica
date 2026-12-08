import streamlit as st
from supabase import create_client
from config import get_secret


@st.cache_resource
def get_client():
    return create_client(get_secret("SUPABASE_URL"), get_secret("SUPABASE_KEY"))


# ---------- EMPRESAS ----------
def listar_empresas():
    return get_client().table("empresas").select("*").order("nombre").execute().data


def crear_empresa(nombre, direccion, telefono):
    get_client().table("empresas").insert(
        {"nombre": nombre, "direccion": direccion, "telefono_contacto": telefono}
    ).execute()


def actualizar_empresa(id_, datos):
    get_client().table("empresas").update(datos).eq("id", id_).execute()


def eliminar_empresa(id_):
    get_client().table("empresas").delete().eq("id", id_).execute()


# ---------- CLIENTES ----------
def listar_clientes(busqueda=""):
    q = get_client().table("clientes").select("*, empresas(nombre)").order("nombre")
    busqueda = busqueda.strip().replace(",", " ").replace("(", " ").replace(")", " ")
    if busqueda:
        q = q.or_(f"nombre.ilike.%{busqueda}%,numero_empleado.ilike.%{busqueda}%")
    return q.execute().data


def crear_cliente(datos):
    get_client().table("clientes").insert(datos).execute()


def actualizar_cliente(id_, datos):
    get_client().table("clientes").update(datos).eq("id", id_).execute()


def eliminar_cliente(id_):
    get_client().table("clientes").delete().eq("id", id_).execute()