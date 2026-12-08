from datetime import date
import pandas as pd
import streamlit as st

import db_mongo as mg
import db_supabase as sb
from config import get_secret

st.set_page_config(page_title="Óptica Convenios", page_icon="", layout="wide")

TURNOS = ["Matutino", "Vespertino", "Nocturno", "Mixto"]


# ---------- utilidades ----------
def login():
    if st.session_state.get("auth"):
        return True
    st.title("Óptica Convenios")
    pwd = st.text_input("Contraseña", type="password")
    esperado = (get_secret("APP_PASSWORD") or "").strip()
    if st.button("Entrar"):
        if pwd.strip() and pwd.strip() == esperado:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta")
            st.write("DEBUG:", bool(esperado), len(esperado), len(pwd.strip()))
            try:
                st.write("Claves en secrets:", list(st.secrets.keys()))
            except Exception as e:
                st.write("Error de secrets:", type(e).__name__, str(e))
    return False


def run(fn, *args, ok="Guardado"):
    try:
        fn(*args)
    except Exception as e:
        st.error(f"Error: {e}")
        return
    st.toast(ok)
    st.rerun()


def elegir_cliente(key):
    clientes = sb.listar_clientes()
    if not clientes:
        st.info("Primero registra un cliente.")
        return None
    return st.selectbox(
        "Cliente", clientes, key=key,
        format_func=lambda c: f"{c['nombre']} (#{c['numero_empleado']})",
    )


# ---------- EMPRESAS (Supabase) ----------
def tab_empresas():
    st.caption(" Datos guardados en **Supabase (SQL)**")
    empresas = sb.listar_empresas()
    if empresas:
        df = pd.DataFrame(empresas).rename(columns={
            "id": "ID", "nombre": "Nombre", "direccion": "Dirección",
            "telefono_contacto": "Teléfono"})
        st.dataframe(df, use_container_width=True, hide_index=True)

    with st.expander(" Nueva empresa"):
        with st.form("nueva_emp", clear_on_submit=True):
            nombre = st.text_input("Nombre *")
            direccion = st.text_input("Dirección")
            tel = st.text_input("Teléfono de contacto")
            if st.form_submit_button("Guardar"):
                if not nombre.strip():
                    st.warning("El nombre es obligatorio.")
                else:
                    run(sb.crear_empresa, nombre.strip(), direccion, tel)

    if empresas:
        with st.expander(" Editar / Eliminar"):
            sel = st.selectbox("Empresa", empresas, format_func=lambda e: e["nombre"], key="emp_sel")
            k = sel["id"]
            with st.form(f"edit_emp_{k}"):
                nombre = st.text_input("Nombre", sel["nombre"])
                direccion = st.text_input("Dirección", sel["direccion"] or "")
                tel = st.text_input("Teléfono", sel["telefono_contacto"] or "")
                c1, c2 = st.columns(2)
                if c1.form_submit_button("Actualizar"):
                    run(sb.actualizar_empresa, k, {
                        "nombre": nombre, "direccion": direccion, "telefono_contacto": tel})
                if c2.form_submit_button("Eliminar"):
                    run(sb.eliminar_empresa, k, ok="Empresa eliminada ")


# ---------- CLIENTES (Supabase) ----------
def tab_clientes():
    st.caption(" Datos guardados en **Supabase (SQL)**")
    q = st.text_input(" Buscar por nombre o número de empleado")
    clientes = sb.listar_clientes(q)
    empresas = sb.listar_empresas()

    if clientes:
        df = pd.DataFrame([{
            "Nombre": c["nombre"], "Teléfono": c["telefono"],
            "No. empleado": c["numero_empleado"], "Turno": c["turno"],
            "Empresa": (c["empresas"] or {}).get("nombre", "—"),
        } for c in clientes])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Sin resultados.")

    with st.expander(" Nuevo cliente"):
        if not empresas:
            st.warning("Primero registra una empresa.")
        else:
            with st.form("nuevo_cli", clear_on_submit=True):
                nombre = st.text_input("Nombre *")
                tel = st.text_input("Teléfono")
                num = st.text_input("Número de empleado *")
                turno = st.selectbox("Turno", TURNOS)
                emp = st.selectbox("Empresa / dependencia", empresas, format_func=lambda e: e["nombre"])
                if st.form_submit_button("Guardar"):
                    if not nombre.strip() or not num.strip():
                        st.warning("Nombre y número de empleado son obligatorios.")
                    else:
                        run(sb.crear_cliente, {
                            "nombre": nombre.strip(), "telefono": tel,
                            "numero_empleado": num.strip(), "turno": turno,
                            "empresa_id": emp["id"]})

    if clientes and empresas:
        with st.expander(" Editar /  Eliminar"):
            sel = st.selectbox("Cliente", clientes, key="cli_sel",
                               format_func=lambda c: f"{c['nombre']} (#{c['numero_empleado']})")
            k = sel["id"]
            idx_emp = next((i for i, e in enumerate(empresas) if e["id"] == sel["empresa_id"]), 0)
            with st.form(f"edit_cli_{k}"):
                nombre = st.text_input("Nombre", sel["nombre"])
                tel = st.text_input("Teléfono", sel["telefono"] or "")
                num = st.text_input("Número de empleado", sel["numero_empleado"])
                turno = st.selectbox("Turno", TURNOS,
                                     index=TURNOS.index(sel["turno"]) if sel["turno"] in TURNOS else 0)
                emp = st.selectbox("Empresa", empresas, index=idx_emp, format_func=lambda e: e["nombre"])
                c1, c2 = st.columns(2)
                if c1.form_submit_button("Actualizar"):
                    run(sb.actualizar_cliente, k, {
                        "nombre": nombre, "telefono": tel, "numero_empleado": num,
                        "turno": turno, "empresa_id": emp["id"]})
                if c2.form_submit_button("Eliminar"):
                    # integración: al borrar el cliente (SQL) también se limpia su historial (NoSQL)
                    try:
                        mg.eliminar_por_cliente(k)
                    except Exception as e:
                        st.error(f"Error en MongoDB: {e}")
                    else:
                        run(sb.eliminar_cliente, k, ok="Cliente y su historial eliminados ")


# ---------- EXÁMENES (MongoDB) ----------
def tab_examenes():
    st.caption(" Datos guardados en **MongoDB Atlas (NoSQL)**")
    c = elegir_cliente("ex_cli")
    if not c:
        return
    docs = mg.listar("examenes", c["id"])

    if docs:
        st.dataframe(pd.DataFrame([{
            "Fecha": d["fecha"].date(),
            "Ojo derecho": d["graduacion"]["od"],
            "Ojo izquierdo": d["graduacion"]["oi"],
            "Observaciones": d.get("observaciones", ""),
        } for d in docs]), use_container_width=True, hide_index=True)
    else:
        st.info("Este cliente aún no tiene exámenes.")

    with st.expander(" Nuevo examen"):
        with st.form("nuevo_ex", clear_on_submit=True):
            f = st.date_input("Fecha del examen", date.today())
            od = st.text_input("Graduación ojo derecho (OD)")
            oi = st.text_input("Graduación ojo izquierdo (OI)")
            obs = st.text_area("Observaciones")
            if st.form_submit_button("Guardar"):
                run(mg.insertar, "examenes", {
                    "cliente_id": c["id"], "fecha": mg.a_datetime(f),
                    "graduacion": {"od": od, "oi": oi}, "observaciones": obs})

    if docs:
        with st.expander(" Editar /  Eliminar"):
            sel = st.selectbox("Examen", docs, key="ex_sel",
                               format_func=lambda d: d["fecha"].strftime("%d/%m/%Y") + " – " + d["graduacion"]["od"])
            k = str(sel["_id"])
            with st.form(f"edit_ex_{k}"):
                f = st.date_input("Fecha", sel["fecha"].date())
                od = st.text_input("OD", sel["graduacion"]["od"])
                oi = st.text_input("OI", sel["graduacion"]["oi"])
                obs = st.text_area("Observaciones", sel.get("observaciones", ""))
                c1, c2 = st.columns(2)
                if c1.form_submit_button("Actualizar"):
                    run(mg.actualizar, "examenes", k, {
                        "fecha": mg.a_datetime(f),
                        "graduacion": {"od": od, "oi": oi}, "observaciones": obs})
                if c2.form_submit_button("Eliminar"):
                    run(mg.eliminar, "examenes", k, ok="Examen eliminado ")


# ---------- ARMAZONES (MongoDB) ----------
def tab_armazones():
    st.caption(" Datos guardados en **MongoDB Atlas (NoSQL)**")
    c = elegir_cliente("ar_cli")
    if not c:
        return
    docs = mg.listar("armazones", c["id"])

    if docs:
        st.dataframe(pd.DataFrame([{
            "Fecha": d["fecha"].date(), "Modelo": d["modelo"],
            "Marca": d.get("marca", ""), "Color": d.get("color", ""),
        } for d in docs]), use_container_width=True, hide_index=True)
    else:
        st.info("Este cliente aún no tiene armazones registrados.")

    with st.expander(" Nuevo armazón"):
        with st.form("nuevo_ar", clear_on_submit=True):
            modelo = st.text_input("Modelo (referencia) *")
            marca = st.text_input("Marca")
            color = st.text_input("Color")
            if st.form_submit_button("Guardar"):
                if not modelo.strip():
                    st.warning("El modelo es obligatorio.")
                else:
                    run(mg.insertar, "armazones", {
                        "cliente_id": c["id"], "modelo": modelo.strip(),
                        "marca": marca, "color": color})

    if docs:
        with st.expander(" Editar /  Eliminar"):
            sel = st.selectbox("Armazón", docs, key="ar_sel",
                               format_func=lambda d: f"{d['modelo']} ({d['fecha'].strftime('%d/%m/%Y')})")
            k = str(sel["_id"])
            with st.form(f"edit_ar_{k}"):
                modelo = st.text_input("Modelo", sel["modelo"])
                marca = st.text_input("Marca", sel.get("marca", ""))
                color = st.text_input("Color", sel.get("color", ""))
                c1, c2 = st.columns(2)
                if c1.form_submit_button("Actualizar"):
                    run(mg.actualizar, "armazones", k,
                        {"modelo": modelo, "marca": marca, "color": color})
                if c2.form_submit_button("Eliminar"):
                    run(mg.eliminar, "armazones", k, ok="Armazón eliminado ")


# ---------- FICHA COMPLETA (integra ambas BD) ----------
def tab_ficha():
    c = elegir_cliente("fi_cli")
    if not c:
        return
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Supabase (SQL)")
        st.caption("Datos personales y laborales")
        st.write(f"**Nombre:** {c['nombre']}")
        st.write(f"**Teléfono:** {c['telefono'] or '—'}")
        st.write(f"**No. empleado:** {c['numero_empleado']}")
        st.write(f"**Turno:** {c['turno']}")
        st.write(f"**Empresa:** {(c['empresas'] or {}).get('nombre', '—')}")

    with col2:
        st.subheader(" MongoDB (NoSQL)")
        st.caption("Historial clínico y armazones")
        exs = mg.listar("examenes", c["id"])
        ars = mg.listar("armazones", c["id"])
        st.write("**Exámenes**")
        if exs:
            for d in exs:
                st.write(f"- {d['fecha'].strftime('%d/%m/%Y')}: OD {d['graduacion']['od']} / OI {d['graduacion']['oi']}")
        else:
            st.write("Sin exámenes.")
        st.write("**Armazones**")
        if ars:
            for d in ars:
                st.write(f"- {d['modelo']} {d.get('marca', '')} {d.get('color', '')}")
        else:
            st.write("Sin armazones.")


# ---------- MAIN ----------
if login():
    st.title("👓 Óptica Convenios")
    st.caption("Gestión de clientes de dependencias y empresas")
    tabs = st.tabs(["Ficha completa", "Clientes", "Empresas", "Exámenes", "Armazones"])
    with tabs[0]: tab_ficha()
    with tabs[1]: tab_clientes()
    with tabs[2]: tab_empresas()
    with tabs[3]: tab_examenes()
    with tabs[4]: tab_armazones()