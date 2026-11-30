import io
from contextlib import nullcontext
import hashlib
import logging
from html import escape
from decimal import Decimal
import os
import re
import unicodedata
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import zxingcpp
from sqlalchemy import create_engine, inspect, text as sql_text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

APP_TITLE = "Inventario Tienda 6"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Cambiar123")

DB_HOST = os.getenv("DB_HOST", "").strip()
DB_PORT = os.getenv("DB_PORT", "5432").strip()
DB_NAME = os.getenv("DB_NAME", "postgres").strip()
DB_USER = os.getenv("DB_USER", "").strip()
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📦",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    :root {
        --epa-yellow:#FED403;
        --epa-blue:#003399;
        --epa-cyan:#009FE3;
        --green:#079455;
        --red:#d92d20;
        --text:#102A43;
        --muted:#52606D;
        --border:#D9E2EC;
        --bg:#FFFDF2;
    }

    .stApp { background: var(--bg); }

    [data-testid="stHeader"] {
        background: var(--epa-yellow);
    }

    .block-container {
        border-top: 8px solid var(--epa-yellow);
    }

    .block-container {
        max-width: 720px;
        padding-top: .65rem;
        padding-bottom: 4rem;
    }

    h1 {
        font-size: 1.4rem !important;
        color: var(--epa-blue);
    }

    .updated-box {
        background:#FFF6B8;
        border:1px solid #F6C900;
        color:var(--epa-blue);
        padding:.75rem .9rem;
        border-radius:14px;
        margin:.5rem 0 1rem;
        font-size:.9rem;
        font-weight:650;
    }

    .metric-grid {
        display:grid;
        grid-template-columns:1fr 1fr;
        gap:.65rem;
        margin:.75rem 0;
    }

    .metric-card {
        background:#fff;
        border:1px solid var(--border);
        border-radius:16px;
        padding:.85rem;
        min-height:88px;
    }

    .metric-card.green {
        background:linear-gradient(180deg,#f0fdf4,#fff);
        border-color:#bbf7d0;
    }

    .metric-card.blue {
        background:linear-gradient(180deg,#E8F6FD,#fff);
        border-color:#9BDCF5;
    }

    .metric-card.yellow {
        background:linear-gradient(180deg,#FFF7C7,#fff);
        border-color:#F3D64E;
    }

    .metric-value {
        font-size:1.35rem;
        font-weight:800;
        line-height:1.1;
        color:var(--text);
        word-break:break-word;
    }

    .green .metric-value { color:var(--green); }
    .blue .metric-value { color:var(--epa-blue); }

    .metric-label {
        margin-top:.35rem;
        color:var(--muted);
        font-size:.8rem;
        font-weight:650;
    }

    .product-card {
        background:#fff;
        border:1px solid var(--border);
        border-radius:16px;
        padding:.9rem;
        margin:.55rem 0;
    }

    .product-code {
        font-size:1.05rem;
        font-weight:800;
        color:var(--text);
    }

    .product-name {
        color:#475467;
        font-size:.9rem;
        margin:.2rem 0 .55rem;
    }

    .product-row {
        display:flex;
        justify-content:space-between;
        gap:.7rem;
        padding:.26rem 0;
        color:#475467;
        font-size:.88rem;
    }

    .product-row b { color:var(--text); }

    div.stButton > button,
    div.stDownloadButton > button,
    div[data-testid="stFormSubmitButton"] > button {
        width:100%;
        min-height:48px;
        border-radius:12px;
        font-weight:800;
        background:var(--epa-blue);
        color:white;
        border:2px solid var(--epa-blue);
    }

    div.stButton > button:hover,
    div.stDownloadButton > button:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {
        background:#002A80;
        color:white;
        border-color:#002A80;
    }

    [data-testid="stTextArea"] textarea,
    [data-testid="stTextInput"] input {
        background:#fff !important;
        color:var(--epa-blue) !important;
        border:2px solid var(--epa-blue) !important;
        border-radius:12px !important;
    }

    [data-testid="stTextArea"] textarea {
        font-size:1.35rem !important;
        font-weight:800 !important;
        line-height:1.55 !important;
        min-height:92px !important;
        letter-spacing:.02em;
    }

    [data-testid="stTextArea"] label p {
        font-size:1.08rem !important;
        font-weight:800 !important;
        color:var(--epa-blue) !important;
    }

    [data-testid="stTextArea"] label,
    [data-testid="stTextInput"] label,
    [data-testid="stFileUploader"] label {
        color:#101828 !important;
        font-weight:700 !important;
    }

    [data-testid="stFileUploaderDropzone"] {
        background:#fffdf2 !important;
        border:1.5px dashed var(--epa-blue) !important;
        border-radius:14px !important;
        min-height:105px !important;
    }

    [data-testid="stFileUploaderDropzone"] * {
        color:#344054 !important;
    }

    [data-testid="stTabs"] button[role="tab"] {
        flex:1;
        min-height:46px;
        font-weight:800;
        color:var(--epa-blue) !important;
    }

    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color:var(--epa-blue) !important;
        border-bottom:4px solid var(--epa-yellow) !important;
    }

    @media(max-width:600px){
        .block-container{
            padding-left:.8rem;
            padding-right:.8rem;
        }
        h1{font-size:1.22rem !important;}
        .metric-value{font-size:1.2rem;}
    }
    
    .location-box {margin-top:1rem;padding:.85rem;background:#fff;border:2px solid #003399;border-radius:14px;}
    .location-title {color:#003399;font-size:1.3rem;font-weight:850;margin-bottom:.75rem;}
    .location-group {margin-top:.8rem;}
    .location-group-title {font-size:1.12rem;font-weight:850;color:#003399;padding:.6rem;background:#eaf2ff;border-radius:8px;}
    .location-group.deposit .location-group-title {background:#FED403;color:#003399;}
    .location-line {margin-top:.55rem;padding:.75rem;border:1px solid #D9E2EC;border-radius:10px;background:#fff;}
    .deposit .location-line {border-left:5px solid #FED403;background:#fffdf2;}
    .location-head {display:flex;justify-content:space-between;align-items:center;gap:.6rem;flex-wrap:wrap;}
    .location-type {font-size:1.05rem;color:#003399;font-weight:750;overflow-wrap:anywhere;}
    .location-qty {font-size:1.45rem;font-weight:850;color:#003399;white-space:nowrap;}
    .location-qty small {font-size:.8rem;font-weight:650;}
    .location-detail {display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.55rem;}
    .location-field {flex:1 1 105px;background:#f1f5f9;border-radius:6px;padding:.4rem .55rem;overflow-wrap:anywhere;}
    .location-field span {display:block;color:#475467;font-size:.82rem;}
    .location-field b {display:block;color:#102A43;font-size:1.12rem;}
    .no-location {color:#52606D;font-size:1rem;}


    [data-testid="stExpander"] details summary p,
    [data-testid="stExpander"] details summary span {
        color:var(--epa-blue) !important;
        font-weight:800 !important;
    }

    /* Selector de búsqueda: mayor legibilidad y azul corporativo EPA. */
    [data-testid="stRadio"] [data-testid="stWidgetLabel"] p,
    [data-testid="stRadio"] [role="radiogroup"] label,
    [data-testid="stRadio"] [role="radiogroup"] label p,
    [data-testid="stRadio"] [role="radiogroup"] label span {
        color:var(--epa-blue) !important;
        font-size:1.18rem !important;
        font-weight:750 !important;
    }


    /* Interfaz corporativa compacta; conserva los componentes nativos. */
    .block-container {padding-top: 1.5rem; border-top:0; max-width:760px;}
    .epa-brand {background:var(--epa-yellow); color:var(--epa-blue); padding:1rem 1.2rem; border-radius:14px;}
    .epa-brand-title {font-size:1.65rem; font-weight:850; line-height:1.2;}
    .epa-brand-sub {font-size:.95rem; font-weight:650; margin-top:.2rem;}
    .updated-box {display:flex; flex-wrap:wrap; justify-content:space-between; gap:.25rem .8rem; background:transparent; border:0; padding:.3rem .1rem; margin:0; font-size:.82rem;}
    [data-testid="stTabs"] [data-baseweb="tab-list"] {gap:.5rem;}
    [data-testid="stTabs"] button[role="tab"] {border:1px solid var(--epa-blue) !important; border-radius:9px; background:#fff; padding:.55rem .75rem;}
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {background:var(--epa-blue); color:white !important; border:1px solid var(--epa-blue) !important;}
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] p {color:white !important;}
    [data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"] {display:none;}
    [data-testid="stRadio"] [role="radiogroup"] {gap:.65rem;}
    [data-testid="stRadio"] [role="radiogroup"] label {border:1px solid var(--epa-blue); background:white; border-radius:9px; padding:.55rem .8rem; margin:0; flex:1; min-height:44px;}
    [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {background:var(--epa-yellow);}
    [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) > div:first-child {background:var(--epa-blue) !important; border-color:var(--epa-blue) !important;}
    [data-testid="stExpander"] details {background:#fff; border:1px solid var(--epa-blue); border-radius:10px;}
    [data-testid="stExpander"] details summary {min-height:48px;}
    [data-testid="stExpander"] details summary p {font-size:1rem !important;}
    .epa-section-label {color:var(--epa-blue); font-size:1rem; font-weight:800; border-top:1px solid var(--border); padding-top:.7rem;}
    .st-key-clear_query button {background:transparent !important; color:var(--epa-blue) !important; border:1px solid var(--epa-blue) !important;}
    .st-key-clear_query button:hover {background:#eaf2ff !important;}
    @media(max-width:600px){.epa-brand-title{font-size:1.4rem;} .epa-brand{padding:.8rem;} [data-testid="stRadio"] [role="radiogroup"] label{padding:.45rem .55rem;}}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_engine():
    if not all([DB_HOST, DB_USER, DB_PASSWORD]):
        st.error("Falta configurar la conexión a Supabase en Render.")
        st.stop()

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=int(DB_PORT),
        database=DB_NAME,
    )
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2, pool_recycle=300, pool_timeout=15, connect_args={"connect_timeout": 10})


@st.cache_resource
def init_db():
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            sql_text(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key VARCHAR(100) PRIMARY KEY,
                    value TEXT
                )
                """
            )
        )

    # Existing installations benefit immediately; new uploads recreate the index.
    try:
        with engine.begin() as conn:
            if inspect(conn).has_table("products"):
                conn.execute(sql_text("CREATE INDEX IF NOT EXISTS idx_products_codigo_match ON products (codigo_match)"))
    except SQLAlchemyError:
        logging.getLogger(__name__).warning("No se pudo crear el índice inicial de productos", exc_info=True)
    return True


def normalize_code(value):
    """
    Código visible/original: conserva ceros iniciales.
    Solo limpia espacios y un posible .0 agregado por Excel.
    """
    value = str(value).strip()
    return re.sub(r"\.0+$", "", value)


def match_code(value):
    """
    Clave interna de cruce.
    Para códigos numéricos elimina ceros iniciales:
    0495089 y 495089 se consideran el mismo artículo.
    """
    value = normalize_code(value)
    if re.fullmatch(r"\d+", value):
        return value.lstrip("0") or "0"
    return value.upper()


def first_nonempty(series):
    for value in series:
        value = str(value).strip()
        if value and value.lower() not in {"nan", "none"}:
            return value
    return ""


def to_number(series):
    return pd.to_numeric(series, errors="coerce").fillna(0.0)


def read_sales(uploaded):
    df = pd.read_excel(
        io.BytesIO(uploaded.getvalue()),
        sheet_name=0,
        dtype=str,
        engine="openpyxl",
    )

    required = {"CODIGO", "DESCRIPCION", "PZAS", "MONTO"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            "Archivo de ventas: faltan columnas "
            + ", ".join(sorted(missing))
        )

    out = pd.DataFrame()
    out["codigo"] = df["CODIGO"].map(normalize_code)
    out["codigo_match"] = out["codigo"].map(match_code)
    out["descripcion_venta"] = df["DESCRIPCION"].astype(str).str.strip()
    out["pzas"] = to_number(df["PZAS"])
    out["monto"] = to_number(df["MONTO"])
    out["existencia_venta"] = (
        to_number(df["EXISTENCIA"]) if "EXISTENCIA" in df.columns else 0.0
    )
    out["precio"] = (
        to_number(df["PRECIO"]) if "PRECIO" in df.columns else 0.0
    )

    return out[out["codigo"].ne("")]


def read_inventory(uploaded):
    df = pd.read_excel(
        io.BytesIO(uploaded.getvalue()),
        sheet_name=0,
        dtype=str,
        engine="openpyxl",
    )

    required = {"CODIGO", "DESCRIPCION", "EXIST"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            "Archivo de existencias: faltan columnas "
            + ", ".join(sorted(missing))
        )

    out = pd.DataFrame()
    out["codigo"] = df["CODIGO"].map(normalize_code)
    out["codigo_match"] = out["codigo"].map(match_code)
    out["descripcion_inv"] = df["DESCRIPCION"].astype(str).str.strip()
    out["existencia"] = to_number(df["EXIST"])

    return out[out["codigo"].ne("")]



def read_locations(uploaded):
    raw = uploaded.getvalue()
    df = None
    last_error = None

    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
        try:
            candidate = pd.read_csv(
                io.BytesIO(raw),
                dtype=str,
                keep_default_na=False,
                encoding=encoding,
            )
            if "ARTICULO" in candidate.columns:
                df = candidate
                break
        except Exception as exc:
            last_error = exc

    if df is None:
        raise ValueError(
            f"Archivo de ubicaciones: no se pudo leer el CSV. {last_error or ''}"
        )

    required = {
        "ARTICULO", "ZONA", "SUBZONA", "ELEMENTO",
        "VIGA", "POSICION", "TIPO_UBICACION", "CANTIDAD"
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            "Archivo de ubicaciones: faltan columnas "
            + ", ".join(sorted(missing))
        )

    out = pd.DataFrame()
    out["codigo"] = df["ARTICULO"].map(normalize_code)
    out["codigo_match"] = out["codigo"].map(match_code)
    out["zona"] = df["ZONA"].astype(str).str.strip()
    out["subzona"] = df["SUBZONA"].astype(str).str.strip()
    out["elemento"] = df["ELEMENTO"].astype(str).str.strip()
    out["viga"] = df["VIGA"].astype(str).str.strip()
    out["posicion"] = df["POSICION"].astype(str).str.strip()
    out["tipo_ubicacion"] = df["TIPO_UBICACION"].astype(str).str.strip()
    out["cantidad"] = pd.to_numeric(
        df["CANTIDAD"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce",
    ).fillna(0.0)

    out = out[out["codigo"].ne("")]

    # Si el mismo artículo aparece repetido exactamente en la misma ubicación,
    # consolidamos esas filas sumando la cantidad.
    group_cols = [
        "codigo_match", "zona", "subzona", "elemento",
        "viga", "posicion", "tipo_ubicacion"
    ]
    out = (
        out.groupby(group_cols, as_index=False, dropna=False)
        .agg(cantidad=("cantidad", "sum"))
    )

    return out


def location_line(row):
    parts = []
    tipo = str(row.get("tipo_ubicacion", "")).strip()
    zona = str(row.get("zona", "")).strip()
    subzona = str(row.get("subzona", "")).strip()
    elemento = str(row.get("elemento", "")).strip()
    viga = str(row.get("viga", "")).strip()
    posicion = str(row.get("posicion", "")).strip()
    cantidad = float(row.get("cantidad", 0) or 0)

    if tipo:
        parts.append(tipo)
    if zona:
        parts.append(zona)
    if subzona:
        parts.append(f"Subzona {subzona}")
    if elemento:
        parts.append(f"Elemento {elemento}")
    if viga:
        parts.append(f"Viga {viga}")
    if posicion:
        parts.append(f"Posición {posicion}")

    if cantidad.is_integer():
        cantidad_texto = f"{int(cantidad):,}"
    else:
        cantidad_texto = f"{cantidad:,.2f}"

    parts.append(f"Cantidad {cantidad_texto}")

    return " · ".join(parts)


def render_location_groups(value):
    groups = {True: [], False: []}
    for line in value.split(" || "):
        parts = [x.strip() for x in line.split(" · ") if x.strip()]
        if not parts:
            continue
        fields, heading = [], []
        qty = None
        for part in parts:
            if part.startswith("Cantidad "):
                try:
                    qty = Decimal(part[9:].replace(",", ""))
                    if not qty.is_finite():
                        qty = None
                except Exception:
                    qty = None
            else:
                match = re.match(r"^(Subzona|Elemento|Viga|Posición) (.*)$", part)
                if match:
                    fields.append(match.groups())
                else:
                    heading.append(part)
        # Only explicit deposit labels; never assume an unknown zone is sales floor.
        normalized = unicodedata.normalize("NFKD", " ".join(parts).lower())
        normalized = "".join(c for c in normalized if not unicodedata.combining(c))
        deposit = bool(re.search(r"\bdepositos?\b", normalized))
        def fmt(n):
            return f"{n:,.0f}" if n == n.to_integral_value() else f"{n:,.2f}"
        title = " · ".join(heading) or "Ubicación registrada"
        detail = "".join(f'<div class="location-field"><span>{escape(k)}</span><b>{escape(v)}</b></div>' for k,v in fields)
        quantity = fmt(qty) if qty is not None else "—"
        html = (f'<div class="location-line"><div class="location-head">'
                f'<div class="location-type">{escape(title)}</div>'
                f'<div class="location-qty">{quantity} <small>uds.</small></div></div>'
                f'<div class="location-detail">{detail}</div></div>')
        groups[deposit].append((qty, html))
    result = []
    for deposit, rows in groups.items():
        if not rows:
            continue
        total = sum((q for q, _ in rows if q is not None), Decimal(0))
        total_text = f" · {fmt(total)} uds. registradas" if all(q is not None for q,_ in rows) else ""
        label = "DEPÓSITO" if deposit else "OTRAS UBICACIONES"
        result.append(f'<div class="location-group {"deposit" if deposit else "other"}"><div class="location-group-title">{label} · {len(rows)} ubic. {total_text}</div>' + "".join(h for _,h in rows) + '</div>')
    return "".join(result)


def aggregate_locations(locations):
    if locations.empty:
        return pd.DataFrame(
            columns=["codigo_match", "ubicaciones", "cantidad_ubicaciones"]
        )

    locations = locations.copy()
    locations["ubicacion_linea"] = locations.apply(location_line, axis=1)

    return (
        locations.groupby("codigo_match", as_index=False)
        .agg(
            ubicaciones=(
                "ubicacion_linea",
                lambda x: " || ".join(
                    dict.fromkeys(v for v in x if str(v).strip())
                ),
            ),
            cantidad_ubicaciones=(
                "ubicacion_linea",
                lambda x: len(set(v for v in x if str(v).strip())),
            ),
        )
    )


def build_products(sales, inventory, locations):
    sales_agg = (
        sales.groupby("codigo_match", as_index=False)
        .agg(
            codigo=("codigo", first_nonempty),
            descripcion_venta=("descripcion_venta", first_nonempty),
            pzas=("pzas", "sum"),
            monto=("monto", "sum"),
            precio=("precio", "max"),
        )
    )

    inv_agg = (
        inventory.groupby("codigo_match", as_index=False)
        .agg(
            codigo_inv=("codigo", first_nonempty),
            descripcion_inv=("descripcion_inv", first_nonempty),
            existencia=("existencia", "sum"),
        )
    )

    products = inv_agg.merge(sales_agg, on="codigo_match", how="outer")

    products["codigo"] = products["codigo"].fillna("")
    mask_codigo = products["codigo"].astype(str).str.strip().eq("")
    products.loc[mask_codigo, "codigo"] = products.loc[mask_codigo, "codigo_inv"].fillna("")

    products["descripcion"] = products["descripcion_venta"].fillna("")
    mask = products["descripcion"].astype(str).str.strip().eq("")
    products.loc[mask, "descripcion"] = (
        products.loc[mask, "descripcion_inv"].fillna("")
    )

    for col in ["existencia", "pzas", "monto", "precio"]:
        products[col] = products[col].fillna(0.0)

    loc_agg = aggregate_locations(locations)
    products = products.merge(loc_agg, on="codigo_match", how="left")
    products["ubicaciones"] = products["ubicaciones"].fillna("")
    products["cantidad_ubicaciones"] = (
        products["cantidad_ubicaciones"].fillna(0).astype(int)
    )

    return products[
        [
            "codigo", "codigo_match", "descripcion", "existencia", "pzas", "monto",
            "precio", "ubicaciones", "cantidad_ubicaciones"
        ]
    ].copy()


def publish_data(products, total_sales, sales_name, inventory_name, connection=None):
    engine = get_engine()

    metadata = {
        "updated_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "sales_file": sales_name,
        "inventory_file": inventory_name,
        "total_sales": f"{float(total_sales):.10f}",
        "product_count": str(len(products)),
    }

    with (engine.begin() if connection is None else nullcontext(connection)) as conn:
        conn.execute(sql_text("SELECT pg_advisory_xact_lock(600601)"))
        products.to_sql(
            "products_upload_tmp",
            conn,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=1000,
        )

        conn.execute(sql_text("DROP TABLE IF EXISTS products"))
        conn.execute(
            sql_text(
                "ALTER TABLE products_upload_tmp RENAME TO products"
            )
        )

        conn.execute(sql_text("CREATE INDEX IF NOT EXISTS idx_products_codigo_match ON products (codigo_match)"))
        conn.execute(sql_text("ANALYZE products"))
        for key, value in metadata.items():
            conn.execute(
                sql_text(
                    """
                    INSERT INTO metadata(key, value)
                    VALUES (:key, :value)
                    ON CONFLICT (key)
                    DO UPDATE SET value = EXCLUDED.value
                    """
                ),
                {"key": key, "value": value},
            )

    if connection is None:
        clear_product_caches()


def clear_product_caches():
    get_metadata.clear()
    products_table_exists.clear()
    query_products.clear()
    search_descriptions.clear()


@st.cache_data(ttl=10, max_entries=1, show_spinner=False)
def get_metadata():
    init_db()
    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            sql_text("SELECT key, value FROM metadata")
        ).fetchall()
    return dict(rows)


@st.cache_data(ttl=20, max_entries=1, show_spinner=False)
def products_table_exists():
    return inspect(get_engine()).has_table("products")


@st.cache_data(ttl=20, max_entries=256, show_spinner=False)
def query_products(codes):
    if not codes:
        return pd.DataFrame()

    engine = get_engine()

    bind_names = [f"c{i}" for i in range(len(codes))]
    placeholders = ",".join(f":{name}" for name in bind_names)
    match_codes = [match_code(code) for code in codes]
    params = {bind_names[i]: match_codes[i] for i in range(len(match_codes))}

    sql = sql_text(
        f"""
        SELECT codigo, codigo_match, descripcion, existencia, pzas, monto, precio, ubicaciones, cantidad_ubicaciones
        FROM products
        WHERE codigo_match IN ({placeholders})
        """
    )

    with engine.connect() as conn:
        df = pd.read_sql_query(sql, conn, params=params)

    order = {match_code(code): i for i, code in enumerate(codes)}
    df["_order"] = df["codigo_match"].map(order)
    return df.sort_values("_order").drop(columns="_order")


def description_terms(value):
    normalized = unicodedata.normalize("NFKD", value.lower())
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    return normalized.split()


@st.cache_data(ttl=20, max_entries=256, show_spinner=False)
def search_descriptions(value):
    terms = description_terms(value)
    if sum(map(len, terms)) < 3:
        return pd.DataFrame()
    # PostgreSQL: literal substring matching, without installing extensions.
    normalized = "translate(lower(coalesce(descripcion, '')), 'áéíóúüñàèìòùâêîôûäëïöç', 'aeiouunaeiouaeiouaeioc')"
    conditions = " AND ".join(
        f"strpos({normalized}, :term{i}) > 0" for i in range(len(terms))
    )
    sql = sql_text(f"""
        SELECT codigo, descripcion FROM products
        WHERE {conditions}
        ORDER BY descripcion, codigo
        LIMIT 31
    """)
    with get_engine().connect() as conn:
        return pd.read_sql_query(sql, conn, params={f"term{i}": t for i, t in enumerate(terms)})


# Separate barcode catalog; daily product uploads never replace it.
scanner = components.declare_component("epa_scanner", path=os.path.join(os.path.dirname(__file__), "scanner"))


def read_external(uploaded):
    uploaded.seek(0)
    filename = uploaded.name.lower()
    if filename.endswith((".xlsx", ".xls")):
        engine = "openpyxl" if filename.endswith(".xlsx") else "xlrd"
        sheets = pd.read_excel(uploaded, sheet_name=None, dtype=str, keep_default_na=False, engine=engine)
    elif filename.endswith(".csv"):
        for encoding in ("utf-8-sig", "cp1252"):
            try:
                uploaded.seek(0)
                sheets = {"CSV": pd.read_csv(uploaded, dtype=str, keep_default_na=False, encoding=encoding, sep=None, engine="python")}
                break
            except UnicodeDecodeError:
                if encoding == "cp1252":
                    raise
    else:
        raise ValueError("Formato no admitido. Usa CSV, XLSX o XLS.")
    frames = []
    for name, sheet in sheets.items():
        sheet.columns = sheet.columns.str.strip().str.lower()
        sheet = sheet.rename(columns={"codiae": "codigo_epa", "codeae": "codigo_externo"})
        if sheet.empty and not len(sheet.columns):
            continue
        if not {"codigo_epa", "codigo_externo"}.issubset(sheet.columns):
            raise ValueError(f"La hoja {name} debe contener CODIAE y CODEAE (o codigo_epa y codigo_externo).")
        frames.append(sheet[["codigo_epa", "codigo_externo"]])
    if not frames:
        raise ValueError("No hay hojas válidas; se conserva el catálogo anterior.")
    df = pd.concat(frames, ignore_index=True)
    df["codigo_match"] = df["codigo_epa"].map(match_code)
    df["codigo_externo"] = df["codigo_externo"].str.strip()
    df = df.loc[df["codigo_match"].ne("") & df["codigo_externo"].ne(""), ["codigo_externo", "codigo_match"]].drop_duplicates()
    if df.empty:
        raise ValueError("No hay equivalencias válidas; se conserva el catálogo anterior.")
    return df


def publish_external(df, filename, connection=None):
    with (get_engine().begin() if connection is None else nullcontext(connection)) as conn:
        conn.execute(sql_text("SELECT pg_advisory_xact_lock(600602)"))
        conn.execute(sql_text("CREATE TABLE IF NOT EXISTS codigos_externos (codigo_externo TEXT NOT NULL, codigo_match TEXT NOT NULL, PRIMARY KEY (codigo_externo, codigo_match))"))
        conn.execute(sql_text("DELETE FROM codigos_externos"))
        df.to_sql("codigos_externos", conn, if_exists="append", index=False, method="multi", chunksize=1000)
        for key, value in {"external_count": str(len(df)), "external_file": filename, "external_updated": datetime.now().strftime("%d/%m/%Y %H:%M")}.items():
            conn.execute(sql_text("INSERT INTO metadata(key,value) VALUES (:key,:value) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value"), {"key": key, "value": value})

    if connection is None:
        clear_external_caches()


def clear_external_caches():
    get_metadata.clear()
    external_table_exists.clear()
    lookup_external.clear()


@st.cache_data(ttl=20, max_entries=1, show_spinner=False)
def external_table_exists():
    return inspect(get_engine()).has_table("codigos_externos")


def barcode_aliases(code):
    # UPC-A and its zero-prefixed EAN-13 representation are equivalent.
    variants = [code]
    if re.fullmatch(r"[0-9]{12}", code):
        variants.append("0" + code)
    elif re.fullmatch(r"0[0-9]{12}", code):
        variants.append(code[1:])
    return variants


@st.cache_data(ttl=20, max_entries=512, show_spinner=False)
def lookup_external(code):
    engine = get_engine()
    variants = barcode_aliases(code.strip())
    if not external_table_exists():
        return []
    with engine.connect() as conn:
        rows = conn.execute(sql_text("SELECT DISTINCT codigo_match FROM codigos_externos WHERE codigo_externo IN (:a,:b) ORDER BY codigo_match"), {"a": variants[0], "b": variants[-1]}).fetchall()
    return [r[0] for r in rows]


def handle_barcode(code):
    code = str(code).strip()
    st.session_state.pop("query_results", None)
    st.session_state["scan_last"] = code
    st.session_state["scan_matches"] = lookup_external(code)
    st.session_state.pop("scan_choice", None)


def scan_panel():
    event = scanner(key="epa_live_scanner", default=None)
    if isinstance(event, dict) and event.get("id") and event.get("id") != st.session_state.get("scan_event"):
        st.session_state["scan_event"] = event["id"]
        if event.get("code"):
            handle_barcode(event["code"])
    photo_col, manual_col = st.columns(2)
    with photo_col:
        with st.expander("Foto del código"):
            # Los expanders de Streamlit montan sus widgets incluso cerrados.
            # No crear camera_input hasta una acción explícita del usuario.
            photo_active = st.checkbox("Abrir cámara para foto", key="scan_photo_enabled", value=False)
            photo = st.camera_input("Fotografía el código de barras", key="scan_photo") if photo_active else None
            if photo is not None and st.button("Leer fotografía", key="scan_photo_read"):
                try:
                    image = Image.open(io.BytesIO(photo.getvalue())).convert("RGB")
                    codes = list(dict.fromkeys(r.text for r in zxingcpp.read_barcodes(image) if r.text))
                    if len(codes) == 1:
                        handle_barcode(codes[0])
                    elif codes:
                        st.warning("Hay varios códigos en la foto. Fotografía solo uno o escríbelo abajo.")
                    else:
                        st.warning("No se pudo leer el código. Acerca la cámara y mejora la iluminación.")
                except Exception:
                    st.error("No se pudo procesar la fotografía.")
    with manual_col:
        with st.expander("Digitar código externo"):
            with st.form("external_manual"):
                manual = st.text_input("Código de barras manual", placeholder="EAN / UPC / código externo")
                if st.form_submit_button("Consultar código externo", type="primary") and manual.strip():
                    handle_barcode(manual)
    if st.session_state.get("scan_last"):
        code = st.session_state["scan_last"]
        matches = st.session_state.get("scan_matches", [])
        st.caption(f"Código leído: {code}")
        if not matches:
            st.warning("Sin equivalencia externa. Verifica que el catálogo esté publicado. Si es un código interno EPA, usa esta opción:")
            if st.button("Consultar como código interno EPA"):
                result = query_products([code])
                if result.empty:
                    st.warning("Código interno no encontrado en los datos de Tienda 6.")
                else:
                    st.session_state["query_results"] = result
        elif len(matches) == 1:
            result = query_products(matches)
            if result.empty:
                st.warning(f"Equivalencia EPA {matches[0]} encontrada, pero el artículo no está en los datos actuales de Tienda 6.")
            else:
                st.session_state["query_results"] = result
        else:
            st.warning("Este código corresponde a varios artículos. Selecciona el correcto.")
            available = query_products(matches)
            labels = dict(zip(available["codigo_match"].astype(str), available["descripcion"].astype(str)))
            chosen = st.selectbox("Artículo EPA", [""] + matches, format_func=lambda c: f"{c} · {labels.get(c, 'No disponible en Tienda 6')}" if c else "Seleccionar artículo", key="scan_choice")
            if chosen:
                result = query_products([chosen])
                if result.empty:
                    st.session_state.pop("query_results", None)
                    st.warning("Artículo no disponible en los datos actuales de Tienda 6.")
                else:
                    st.session_state["query_results"] = result
            else:
                st.session_state.pop("query_results", None)


def select_description_mode():
    st.session_state.pop("query_results", None)
    for key in ("scan_last", "scan_matches", "scan_choice"):
        st.session_state.pop(key, None)


def change_search_mode():
    st.session_state["scan_open"] = False
    select_description_mode()


def toggle_scan_panel():
    st.session_state["scan_open"] = not st.session_state.get("scan_open", False)
    select_description_mode()


def clear_description_selection():
    select_description_mode()
    st.session_state.pop("description_selection", None)


def clear_description_query():
    clear_description_selection()
    st.session_state["description_query"] = ""


def clear_codes():
    select_description_mode()
    st.session_state["query_codes"] = ""
    st.session_state.pop("query_results", None)


def upload_fingerprint(uploaded):
    return (uploaded.name, hashlib.sha256(uploaded.getvalue()).hexdigest())


def prepare_product_upload(sales_file, inventory_file, locations_file):
    key = tuple(upload_fingerprint(f) for f in (sales_file, inventory_file, locations_file))
    cached = st.session_state.get("prepared_product_upload")
    if cached is not None and cached[0] == key:
        return cached[1]
    sales = read_sales(sales_file)
    inventory = read_inventory(inventory_file)
    locations = read_locations(locations_file)
    products = build_products(sales, inventory, locations)
    result = (sales, inventory, locations, products)
    st.session_state["prepared_product_upload"] = (key, result)
    return result


def prepare_external_upload(uploaded):
    key = upload_fingerprint(uploaded)
    cached = st.session_state.get("prepared_external_upload")
    if cached is not None and cached[0] == key:
        return cached[1]
    external = read_external(uploaded)
    ambiguous = int((external.groupby("codigo_externo")["codigo_match"].nunique() > 1).sum())
    result = (external, ambiguous)
    st.session_state["prepared_external_upload"] = (key, result)
    return result


metadata = get_metadata()

st.markdown('''<div class="epa-brand"><div class="epa-brand-title">EPA | Inventario</div><div class="epa-brand-sub">Tienda 6 · Quetzaltenango</div></div>''', unsafe_allow_html=True)

if metadata:
    st.markdown(
        f"""
        <div class="updated-box">
            <span>Actualizado: {escape(str(metadata.get('updated_at', '—')))}</span>
            <span>{int(metadata.get('product_count', '0')):,} productos</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.warning("Aún no se han publicado datos.")

tab_query, tab_admin = st.tabs(["Consulta", "Administración"])

with tab_query:
    if not products_table_exists():
        st.info("Primero publica los archivos desde Administración.")
    else:
        mode = st.radio("Buscar artículo", ["Código", "Descripción"], horizontal=True,
                        key="search_mode_v2", on_change=change_search_mode)
        if mode == "Descripción":
            description = st.text_input(
                "Descripción del artículo", placeholder="Ej.: taladro 20V",
                key="description_query", on_change=clear_description_selection,
            )
            if sum(map(len, description_terms(description))) < 3:
                st.caption("Escribe al menos 3 caracteres y pulsa Enter.")
            else:
                matches = search_descriptions(description)
                if matches.empty:
                    st.info("No se encontraron artículos con esa descripción.")
                else:
                    if len(matches) > 30:
                        st.caption("Mostrando las primeras 30 coincidencias. Añade palabras para precisar.")
                    else:
                        st.caption(f"{len(matches)} coincidencias")
                    matches = matches.head(30)
                    labels = dict(zip(matches["codigo"].astype(str), matches["descripcion"].astype(str)))
                    chosen = st.multiselect(
                        "Selecciona uno o varios artículos", options=list(labels),
                        format_func=lambda code: f"{code} · {labels[code]}",
                        key="description_selection", on_change=select_description_mode,
                    )
                    if st.button("Consultar seleccionados", type="primary", disabled=not chosen, use_container_width=True):
                        select_description_mode()
                        st.session_state["query_results"] = query_products(chosen)
        else:
            with st.form("query_form"):
                query_text = st.text_area(
                    "Códigos a consultar",
                    placeholder="Escribe o pega los códigos aquí\nUn código por línea",
                    height=100,
                    key="query_codes",
                )
                submitted = st.form_submit_button(
                    "Consultar",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                select_description_mode()
                codes = []
                for token in re.split(r"[\n,;\s]+", query_text.strip()):
                    code = normalize_code(token)
                    if code and code not in codes:
                        codes.append(code)

                if not codes:
                    st.warning("Ingresa al menos un código.")
                else:
                    result = query_products(codes)

                    found = (
                        set(result["codigo_match"].astype(str))
                        if not result.empty
                        else set()
                    )
                    missing = [
                        code for code in codes
                        if match_code(code) not in found
                    ]

                    if missing:
                        missing_df = pd.DataFrame(
                            {
                                "codigo": missing,
                                "codigo_match": [match_code(c) for c in missing],
                                "descripcion": ["No encontrado"] * len(missing),
                                "existencia": [0.0] * len(missing),
                                "pzas": [0.0] * len(missing),
                                "monto": [0.0] * len(missing),
                                "precio": [0.0] * len(missing),
                                "ubicaciones": [""] * len(missing),
                                "cantidad_ubicaciones": [0] * len(missing),
                            }
                        )
                        result = pd.concat(
                            [result, missing_df],
                            ignore_index=True,
                        )
                        order = {
                            match_code(code): i for i, code in enumerate(codes)
                        }
                        result["_order"] = result["codigo_match"].map(order)
                        result = result.sort_values("_order").drop(
                            columns="_order"
                        )

                    st.session_state["query_results"] = result

        st.markdown('<div class="epa-section-label">Consulta por código de barras</div>', unsafe_allow_html=True)
        scan_panel()
        st.button("Limpiar consulta", on_click=clear_codes if mode == "Código" else clear_description_query, use_container_width=True, key="clear_query", type="secondary")

        if "query_results" in st.session_state:
            result = st.session_state["query_results"].copy()

            total_sales = float(
                metadata.get("total_sales", 0) or 0
            )

            selected_sales = float(result["monto"].sum())
            selected_stock = float(result["existencia"].sum())
            selected_units = float(result["pzas"].sum())

            selected_share = (
                selected_sales / total_sales * 100
                if total_sales
                else 0.0
            )

            # Precio de venta destacado antes del resumen.
            if len(result) == 1:
                sale_price = float(result.iloc[0]["precio"])
                st.markdown(
                    (
                        f'<div class="metric-card yellow" style="margin:.75rem 0;">'
                        f'<div class="metric-value" style="font-size:1.65rem;">Q {sale_price:,.2f}</div>'
                        f'<div class="metric-label" style="font-size:.92rem;">Precio de venta</div>'
                        f'</div>'
                    ),
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("### Precio de venta por código")
                price_cards = '<div class="metric-grid">'
                for _, price_row in result.iterrows():
                    price_cards += (
                        f'<div class="metric-card yellow">'
                        f'<div class="metric-value">Q {float(price_row["precio"]):,.2f}</div>'
                        f'<div class="metric-label">{price_row["codigo"]}</div>'
                        f'</div>'
                    )
                price_cards += '</div>'
                st.markdown(price_cards, unsafe_allow_html=True)

            st.markdown("### Resumen")

            summary_html = (
                f'<div class="metric-grid">'
                f'<div class="metric-card green">'
                f'<div class="metric-value">Q {selected_sales:,.2f}</div>'
                f'<div class="metric-label">Venta total códigos</div>'
                f'</div>'
                f'<div class="metric-card blue">'
                f'<div class="metric-value">{selected_share:.4f}%</div>'
                f'<div class="metric-label">% sobre venta total</div>'
                f'</div>'
                f'<div class="metric-card">'
                f'<div class="metric-value">{selected_stock:,.0f}</div>'
                f'<div class="metric-label">Existencia combinada</div>'
                f'</div>'
                f'<div class="metric-card">'
                f'<div class="metric-value">{selected_units:,.0f}</div>'
                f'<div class="metric-label">Piezas vendidas</div>'
                f'</div>'
                f'</div>'
            )
            st.markdown(summary_html, unsafe_allow_html=True)

            st.markdown(f"### Detalle de {len(result)} códigos")

            for _, row in result.iterrows():
                stock = float(row["existencia"])
                stock_color = (
                    "#d92d20" if stock <= 0 else "#079455"
                )

                card = (
                    f'<div class="product-card">'
                    f'<div class="product-code">{row["codigo"]}</div>'
                    f'<div class="product-name">{row["descripcion"]}</div>'
                    f'<div class="product-row">'
                    f'<span>Existencia</span>'
                    f'<b style="color:{stock_color}">{stock:,.0f}</b>'
                    f'</div>'
                    f'<div class="product-row">'
                    f'<span>Precio de venta</span>'
                    f'<b>Q {float(row["precio"]):,.2f}</b>'
                    f'</div>'
                    f'<div class="product-row">'
                    f'<span>Venta</span>'
                    f'<b>Q {float(row["monto"]):,.2f}</b>'
                    f'</div>'
                    f'<div class="product-row">'
                    f'<span>Piezas vendidas</span>'
                    f'<b>{float(row["pzas"]):,.0f}</b>'
                    f'</div>'
                )

                ubicaciones = str(row.get("ubicaciones", "") or "").strip()

                if ubicaciones:
                    location_rows = render_location_groups(ubicaciones)
                    card += (
                        f'<div class="location-box">'
                        f'<div class="location-title">📍 Ubicaciones ({int(row.get("cantidad_ubicaciones", 0))})</div>'
                        f'{location_rows}'
                        f'</div>'
                    )
                else:
                    card += (
                        f'<div class="location-box">'
                        f'<div class="location-title">📍 Ubicación</div>'
                        f'<div class="no-location">Sin ubicación registrada</div>'
                        f'</div>'
                    )

                card += '</div>'
                st.markdown(card, unsafe_allow_html=True)

            export = result.drop(columns=["codigo_match"], errors="ignore").rename(
                columns={
                    "codigo": "Código",
                    "descripcion": "Descripción",
                    "existencia": "Existencia",
                    "pzas": "Piezas vendidas",
                    "monto": "Venta",
                    "precio": "Precio",
                    "ubicaciones": "Ubicaciones",
                    "cantidad_ubicaciones": "Cantidad ubicaciones",
                }
            )

            st.download_button(
                "⬇️ Descargar resultados",
                data=export.to_csv(index=False).encode("utf-8-sig"),
                file_name="consulta_codigos.csv",
                mime="text/csv",
            )

with tab_admin:
    st.markdown("### Actualización de datos")
    st.caption("Publica ventas, existencias y ubicaciones juntas. Los códigos externos son opcionales y se conservan si no cargas un archivo nuevo.")
    password = st.text_input("Clave de administrador", type="password", placeholder="Ingresa la clave")
    if password:
        if password != ADMIN_PASSWORD:
            st.error("Clave incorrecta.")
        else:
            st.success("Acceso autorizado.")
            if st.session_state.get("update_success"):
                st.success(st.session_state.pop("update_success"))
            generation = st.session_state.get("upload_generation", 0)
            sales_file = st.file_uploader("1. Ventas — Vta2026.xlsx", type=["xlsx"], key=f"sales_upload_{generation}")
            inventory_file = st.file_uploader("2. Existencias — fallaApp.xlsx", type=["xlsx"], key=f"inventory_upload_{generation}")
            locations_file = st.file_uploader("3. Ubicaciones — XXVEProductAisleRack.csv", type=["csv"], key=f"locations_upload_{generation}")
            st.divider()
            st.markdown("### Catálogo de códigos externos (opcional)")
            if metadata.get("external_count"):
                st.info(f"Equivalencias publicadas: {int(metadata['external_count']):,} · {metadata.get('external_updated', '')}")
            external_file = st.file_uploader("4. Códigos externos — Excel o CSV", type=["xlsx", "xls", "csv"], key=f"external_upload_{generation}")
            st.caption("Carga el catálogo completo solo cuando quieras actualizarlo. Si lo dejas vacío, no se modifica.")

            daily_files = [sales_file, inventory_file, locations_file]
            daily_selected = any(f is not None for f in daily_files)
            daily_complete = all(f is not None for f in daily_files)
            valid = True
            products = None
            external = None
            if daily_selected and not daily_complete:
                st.warning("Para actualizar los productos debes seleccionar los tres archivos: ventas, existencias y ubicaciones.")
                valid = False
            if daily_complete:
                try:
                    sales, inventory, locations, products = prepare_product_upload(sales_file, inventory_file, locations_file)
                    if products.empty:
                        raise ValueError("No hay productos válidos.")
                    total_sales = float(sales["monto"].sum())
                    sales_codes = set(sales["codigo_match"])
                    inv_codes = set(inventory["codigo_match"])
                    st.markdown("### Validación de productos")
                    c1, c2 = st.columns(2)
                    c1.metric("Venta total", f"Q {total_sales:,.2f}")
                    c2.metric("Códigos cruzados", f"{len(sales_codes & inv_codes):,}")
                    c3, c4 = st.columns(2)
                    c3.metric("Códigos ventas", f"{len(sales_codes):,}")
                    c4.metric("Códigos existencias", f"{len(inv_codes):,}")
                    st.info(f"Se guardarán {len(products):,} productos consolidados y {len(locations):,} ubicaciones consolidadas.")
                except Exception as exc:
                    valid = False
                    st.error(f"No se pudieron validar los productos: {exc}")
            if external_file is not None:
                try:
                    external, ambiguous = prepare_external_upload(external_file)
                    st.info(f"{len(external):,} equivalencias únicas · {ambiguous} códigos con varios artículos.")
                except Exception as exc:
                    valid = False
                    st.error(f"No se pudo validar el catálogo: {exc}")
            if external_file is None:
                st.caption("Códigos externos: se conserva el catálogo publicado.")
            if not daily_selected:
                st.caption("Productos: se conservan los datos publicados si actualizas solo códigos externos.")
            if st.button("Actualizar datos", type="primary", disabled=not (valid and (products is not None or external is not None)), key="publish_all"):
                try:
                    with st.spinner("Actualizando datos…"):
                        with get_engine().begin() as conn:
                            if products is not None:
                                publish_data(products, total_sales, sales_file.name, inventory_file.name, connection=conn)
                            if external is not None:
                                publish_external(external, external_file.name, connection=conn)
                except Exception as exc:
                    st.error(f"No se completó la actualización. Se conservan los datos anteriores: {exc}")
                else:
                    if products is not None:
                        clear_product_caches()
                    if external is not None:
                        clear_external_caches()
                    for key in ("query_results", "scan_last", "scan_matches", "scan_choice", "prepared_product_upload", "prepared_external_upload"):
                        st.session_state.pop(key, None)
                    updated = []
                    if products is not None:
                        updated.append("ventas, existencias y ubicaciones")
                    if external is not None:
                        updated.append("códigos externos")
                    st.session_state["update_success"] = "Actualización completada: " + " y ".join(updated) + "."
                    st.session_state["upload_generation"] = generation + 1
                    st.rerun()
