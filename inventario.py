import streamlit as st
import pandas as pd
from datetime import datetime, date
import os

# Configuración de página
st.set_page_config(page_title="ÁgilMarket", layout="wide")

# --- ARCHIVOS ---
FILE_INV = "inventario_cooratiendas.csv"
FILE_VTS = "historial_ventas.csv"
FILE_LOG = "auditoria.csv"

# --- AUTOCREACIÓN DE ARCHIVOS ---
def inicializar_archivos():
    if not os.path.exists(FILE_INV):
        pd.DataFrame(columns=["Producto", "Cantidad", "Precio", "Categoria", "Stock Minimo", "Vencimiento"]).to_csv(FILE_INV, index=False)
    if not os.path.exists(FILE_VTS):
        pd.DataFrame(columns=["ID_Venta", "Fecha", "Detalle", "Total", "Estado"]).to_csv(FILE_VTS, index=False)
    if not os.path.exists(FILE_LOG):
        pd.DataFrame(columns=["Fecha", "Usuario", "Accion", "Detalle"]).to_csv(FILE_LOG, index=False)

inicializar_archivos()

def cargar_datos():
    return pd.read_csv(FILE_INV), pd.read_csv(FILE_VTS), pd.read_csv(FILE_LOG)

# --- ESTADOS DE SESIÓN ---
if "carrito" not in st.session_state or isinstance(st.session_state.carrito, list):
    st.session_state.carrito = {}

if "admin_logueado" not in st.session_state:
    st.session_state.admin_logueado = False
if "edit_idx" not in st.session_state:
    st.session_state.edit_idx = None

df_inv, df_vts, df_log = cargar_datos()

def registrar_log(accion, detalle):
    nuevo = pd.DataFrame([{"Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), 
                           "Usuario": "Admin" if st.session_state.admin_logueado else "Cajero", 
                           "Accion": accion, "Detalle": detalle}])
    nuevo.to_csv(FILE_LOG, mode='a', header=False, index=False)

# --- INTERFAZ ---
st.title("🏬 ÁgilMarket")
t1, t2, t3, t4 = st.tabs(["🛒 Ventas", "📦 Inventario", "📝 Historial", "🕵️ Auditoría"])

# ==========================================
# TAB 1: VENTAS (CARRITO)
# ==========================================
with t1:
    c1, c2 = st.columns([1, 1.2])
    with c1:
        st.subheader("Selección de Productos")
        lista_prods = df_inv[df_inv["Cantidad"] > 0]["Producto"].tolist()
        
        if lista_prods:
            p_sel = st.selectbox("Producto", lista_prods)
            info = df_inv[df_inv["Producto"] == p_sel].iloc[0]
            en_carro = st.session_state.carrito.get(p_sel, {}).get('cant', 0)
            disponible = int(info["Cantidad"]) - en_carro
            
            cant_v = st.number_input(f"Cantidad (Disponible: {disponible})", min_value=1, max_value=max(1, disponible), value=1)
            
            if st.button("➕ Añadir al Carrito"):
                if disponible >= cant_v:
                    if p_sel in st.session_state.carrito:
                        st.session_state.carrito[p_sel]['cant'] += cant_v
                        st.session_state.carrito[p_sel]['subtotal'] = int(st.session_state.carrito[p_sel]['cant'] * info["Precio"])
                    else:
                        st.session_state.carrito[p_sel] = {
                            "cant": int(cant_v), 
                            "precio": int(info["Precio"]), 
                            "subtotal": int(cant_v * info["Precio"])
                        }
                    st.rerun()
        else: st.warning("Sin stock disponible.")

    with c2:
        st.subheader("Factura Actual")
        if st.session_state.carrito:
            items_v = [{"Producto": k, "Cant": v['cant'], "Precio U.": v['precio'], "Subtotal": v['subtotal']} for k, v in st.session_state.carrito.items()]
            df_c = pd.DataFrame(items_v)
            st.table(df_c.assign(
                Subtotal=lambda x: x['Subtotal'].map("${:,.0f}".format),
                **{"Precio U.": lambda x: x['Precio U.'].map("${:,.0f}".format)}
            ))
            
            total_v = int(sum(item['Subtotal'] for item in items_v))
            st.markdown(f"## TOTAL: ${total_v:,.0f}")
            
            if st.button("✅ Confirmar Venta"):
                id_f = f"FAC-{datetime.now().strftime('%M%S')}"
                resumen = []
                for p, d in st.session_state.carrito.items():
                    idx = df_inv[df_inv["Producto"] == p].index[0]
                    df_inv.at[idx, "Cantidad"] -= d['cant']
                    resumen.append(f"{d['cant']}x {p}")
                
                nueva_v = pd.DataFrame([{"ID_Venta": id_f, "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "Detalle": "; ".join(resumen), "Total": total_v, "Estado": "Completada"}])
                df_inv.to_csv(FILE_INV, index=False)
                nueva_v.to_csv(FILE_VTS, mode='a', header=False, index=False)
                st.session_state.carrito = {}
                st.success("¡Venta Exitosa!")
                st.rerun()
            if st.button("🗑️ Vaciar Carrito"):
                st.session_state.carrito = {}
                st.rerun()

# ==========================================
# TAB 2: INVENTARIO 
# ==========================================
with t2:
    if not st.session_state.admin_logueado:
        with st.form("login_admin"):
            clave = st.text_input("Clave Admin", type="password")
            if st.form_submit_button("Entrar"):
                if clave == "admin123":
                    st.session_state.admin_logueado = True
                    st.rerun()
    else:
        st.button("🔒 Salir de Admin", on_click=lambda: st.session_state.update({"admin_logueado": False}))
        
        # FORMULARIO DE GESTIÓN
        if st.session_state.edit_idx is not None:
            idx = st.session_state.edit_idx
            with st.form("form_edicion"):
                st.info(f"Modificando: {df_inv.at[idx, 'Producto']}")
                c1, c2, c3 = st.columns(3)
                enom = c1.text_input("Nombre", value=df_inv.at[idx, 'Producto'])
                ecat = c2.selectbox("Categoría", ["Granos", "Lácteos", "Aseo", "Carnes", "Bebidas", "Otros"])
                even = c3.date_input("Vencimiento")
                c4, c5, c6 = st.columns(3)
                ecan = c4.number_input("Stock", value=int(df_inv.at[idx, 'Cantidad']))
                epre = c5.number_input("Precio", value=float(df_inv.at[idx, 'Precio']))
                emin = c6.number_input("Mínimo", value=int(df_inv.at[idx, 'Stock Minimo']))
                if st.form_submit_button("💾 Guardar Cambios"):
                    df_inv.loc[idx] = [enom, ecan, epre, ecat, emin, str(even)]
                    df_inv.to_csv(FILE_INV, index=False)
                    registrar_log("Edición", f"Actualizó {enom}")
                    st.session_state.edit_idx = None
                    st.rerun()
        else:
            with st.expander("➕ Nuevo Producto"):
                with st.form("form_creacion"):
                    c1, c2, c3 = st.columns(3)
                    n_nom = c1.text_input("Nombre")
                    n_cat = c2.selectbox("Categoría", ["Granos", "Lácteos", "Aseo", "Carnes", "Bebidas", "Otros"])
                    n_ven = c3.date_input("Vencimiento", date.today())
                    c4, c5, c6 = st.columns(3)
                    n_can = c4.number_input("Stock", min_value=0)
                    n_pre = c5.number_input("Precio", min_value=0.0)
                    n_min = c6.number_input("Mínimo", value=5)
                    if st.form_submit_button("Registrar"):
                        nueva_f = pd.DataFrame([{"Producto": n_nom, "Cantidad": n_can, "Precio": n_pre, "Categoria": n_cat, "Stock Minimo": n_min, "Vencimiento": str(n_ven)}])
                        pd.concat([df_inv, nueva_f], ignore_index=True).to_csv(FILE_INV, index=False)
                        registrar_log("Creación", f"Agregó {n_nom}")
                        st.rerun()

        # LISTADO DE PRODUCTOS
        st.divider()
        st.subheader("Listado de Inventario")
        for i, r in df_inv.iterrows():
            col = st.columns([2, 1, 1, 1, 0.5, 0.5])
            col[0].write(f"**{r['Producto']}**")
            color = 'red' if r['Cantidad'] <= r['Stock Minimo'] else 'green'
            col[1].markdown(f":{color}[Cant: {r['Cantidad']}]")
            col[2].write(f"${r['Precio']:,.0f}")
            col[3].write(f"⌛ {r['Vencimiento']}")
            if col[4].button("✏️", key=f"btn_edit_{i}"):
                st.session_state.edit_idx = i
                st.rerun()
            if col[5].button("🗑️", key=f"btn_del_{i}"):
                p_borrado = df_inv.at[i, 'Producto']
                df_inv.drop(i).to_csv(FILE_INV, index=False)
                registrar_log("Eliminación", f"Borró {p_borrado}")
                st.rerun()

# ==========================================
# TAB 3: HISTORIAL 
# ==========================================
with t3:
    st.subheader("Registro de Ventas")
    df_vts_v = pd.read_csv(FILE_VTS)
    
    # Encabezados
    h = st.columns([1, 1.5, 3, 1, 1, 0.5])
    h[0].write("**ID**"); h[1].write("**Fecha**"); h[2].write("**Detalle**")
    h[3].write("**Total**"); h[4].write("**Estado**"); h[5].write("**Acción**")
    st.divider()

    for i, v in df_vts_v.iterrows():
        col_v = st.columns([1, 1.5, 3, 1, 1, 0.5])
        col_v[0].write(v['ID_Venta'])
        col_v[1].write(v['Fecha'])
        col_v[2].write(v['Detalle'])
        col_v[3].write(f"${v['Total']:,.0f}")
        col_v[4].write(v['Estado'])
        
        if v['Estado'] == "Completada":
            if col_v[5].button("🚫", key=f"an_vta_{i}"):
                for d in v['Detalle'].split("; "):
                    try:
                        c_r, p_r = d.split("x ", 1)
                        if p_r in df_inv["Producto"].values:
                            idx = df_inv[df_inv["Producto"] == p_r].index[0]
                            df_inv.at[idx, "Cantidad"] += int(c_r)
                    except: pass
                df_vts_v.at[i, "Estado"] = "ANULADA"
                df_inv.to_csv(FILE_INV, index=False)
                df_vts_v.to_csv(FILE_VTS, index=False)
                registrar_log("Anulación", f"Venta {v['ID_Venta']} anulada")
                st.rerun()
        else:
            col_v[5].write(" ")

# ==========================================
# TAB 4: AUDITORÍA
# ==========================================
with t4:
    st.subheader("Bitácora de Seguridad")
    if os.path.exists(FILE_LOG):
        st.dataframe(pd.read_csv(FILE_LOG).sort_index(ascending=False), width=1500)