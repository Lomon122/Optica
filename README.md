# Óptica Convenios

Aplicación web para administrar clientes de una óptica que atiende a trabajadores de dependencias y empresas. Usa dos bases de datos en la nube.

## Tecnologías
Python, Streamlit, Supabase (PostgreSQL), MongoDB Atlas, pymongo, supabase-py, python-dotenv, pandas.

## Qué guarda cada base
- **Supabase (SQL):** tablas `empresas` y `clientes`.
- **MongoDB Atlas (NoSQL):** colecciones `examenes` y `armazones`, enlazadas con `cliente_id`.

## Conexión
- Supabase: `create_client(SUPABASE_URL, SUPABASE_KEY)` (HTTPS).
- MongoDB: `MongoClient(MONGO_URI)` con URI `mongodb+srv://` (TLS).
- Las credenciales se leen de variables de entorno (`.env` en local, Secrets en Streamlit Cloud). Nunca se suben al repositorio.

## Instalación local
1. `python -m venv .venv` y activar el entorno.
2. `pip install -r requirements.txt`
3. Copiar `.env.example` a `.env` y llenar los valores.
4. `python -m streamlit run app.py`
