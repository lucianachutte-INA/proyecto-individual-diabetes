from pathlib import Path
import json
from datetime import date
from uuid import uuid4
import joblib
import pandas as pd
import streamlit as st
import altair as alt

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="SIGA | Gestión de altas", page_icon="🏥", layout="wide")

@st.cache_resource
def load_model():
    return joblib.load(ROOT / "models/random_forest.joblib")

@st.cache_data
def load_metadata():
    return json.loads((ROOT / "models/metadata.json").read_text(encoding="utf-8"))

m = load_metadata()
model = load_model()
st.markdown("""
<style>
.stApp {background:#F4F7FA;}
.block-container {max-width:1250px;padding-top:5rem;padding-bottom:3rem;}
[data-testid="stSidebar"] {background:#123B4A;}
[data-testid="stSidebar"] * {color:#F4F7FA;}
[data-testid="stSidebar"] button {text-align:left;justify-content:flex-start;border:1px solid transparent;background:transparent;}
[data-testid="stSidebar"] button[kind="primary"] {background:#176B70;border-color:#258A89;}
[data-testid="stSidebar"] button:hover {background:#20566A;color:white;border-color:#258A89;}
[data-testid="stSidebar"] button p {color:white!important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#E1EEF0;}
[data-testid="stMetric"] {background:white;border:1px solid #E1E8ED;border-radius:14px;padding:18px;box-shadow:0 3px 12px #123B4A08;}
[data-testid="stForm"] {background:white;border:1px solid #E1E8ED;border-radius:16px;padding:22px;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px;background:white;}
.stButton button,.stDownloadButton button {border-radius:9px;font-weight:600;}
h1,h2,h3 {letter-spacing:-.025em;}
.siga-brand {font-size:34px;font-weight:800;letter-spacing:2px;color:white;}
.siga-sub {font-size:13px;color:#BFDDE1;line-height:1.5;margin-bottom:24px;}
.siga-banner {background:linear-gradient(110deg,#123B4A,#176B70);color:white;padding:25px 28px;border-radius:16px;margin:0 0 22px;}
.siga-banner h2 {color:white;margin:0;padding:0;font-size:26px;}
.siga-banner p {color:#D9EEEE;margin:8px 0 0;}
</style>
""",unsafe_allow_html=True)

if "records" not in st.session_state:
    st.session_state.records=[]
if "page" not in st.session_state:
    st.session_state.page = "Panel general"

def navigate(destination):
    st.session_state.page = destination

with st.sidebar:
    st.markdown('<div class="siga-brand">✚ SIGA</div><div class="siga-sub">Sistema Integral de Gestión de Altas</div>',unsafe_allow_html=True)
    for name, icon in [("Panel general","▦"),("Evaluar paciente","＋"),("Seguimientos","☷"),("Indicadores","▥"),("Centro de ayuda","ⓘ")]:
        st.button(f"{icon}  {name}",key="nav_"+name,type="primary" if st.session_state.page==name else "secondary",use_container_width=True,on_click=navigate,args=(name,))
    st.divider()
    st.caption("Gestión de camas y seguimiento post-alta")
    st.caption("Entorno de demostración · Sin datos personales")

page=st.session_state.page
st.caption("SIGA / "+page)
st.caption("Modo demostración · Solo casos ficticios · No validado para decisiones clínicas")

def banner(title,subtitle):
    st.markdown(f'<div class="siga-banner"><h2>{title}</h2><p>{subtitle}</p></div>',unsafe_allow_html=True)

def records_df():
    return pd.DataFrame(st.session_state.records,columns=["Caso","Fecha","Puntaje","Alerta","Prioridad","Estado","Acción","Fecha de contacto"])

def metrics():
    df=records_df()
    a,b,c,d=st.columns(4)
    a.metric("Evaluaciones registradas",len(df))
    b.metric("Alertas del modelo",int((df["Alerta"]=="Sí").sum()))
    c.metric("Seguimientos abiertos",int(df["Estado"].isin(["Pendiente","Programado"]).sum()))
    d.metric("Seguimientos completados",int((df["Estado"]=="Completado").sum()))


labels = {
    "Female":"Femenino","Male":"Masculino","Caucasian":"Caucásica",
    "AfricanAmerican":"Afroamericana","Asian":"Asiática","Hispanic":"Hispana",
    "Other":"Otro","Sin_Dato":"Sin dato","Emergency":"Emergencia","Urgent":"Urgente",
    "Elective":"Programada","Newborn":"Recién nacido","Trauma Center":"Centro de trauma",
    "No_Mapeado_Null":"Sin dato / no mapeado","Domicilio_con_Asistencia":"Domicilio con asistencia",
    "Derivacion_Cuidado_Subagudo_Rehab":"Cuidados subagudos / rehabilitación",
    "Otro_Hospital_Institucion":"Otro hospital / institución","Alta_Voluntaria_AMA":"Alta voluntaria",
    "Guardia_Emergencia":"Guardia / emergencia","Derivacion_Medica":"Derivación médica",
    "Transferencia_Otro_Centro":"Transferencia de otro centro","InternalMedicine":"Medicina interna",
    "Family/GeneralPractice":"Medicina general / familiar","Cardiology":"Cardiología",
    "Surgery-General":"Cirugía general","Orthopedics":"Ortopedia","Emergency/Trauma":"Emergencias / trauma",
    "Otras_Especialidades":"Otras especialidades","Circulatory":"Circulatorio","Neoplasms":"Neoplasias",
    "Respiratory":"Respiratorio","Injury":"Lesiones","Musculoskeletal":"Musculoesquelético",
    "Digestive":"Digestivo","Genitourinary":"Genitourinario","Missing":"Sin dato",
    "No_Medido":"No medido","Norm":"Normal","Steady":"Sin cambio","Down":"Disminución",
    "Up":"Aumento","Ch":"Sí","Yes":"Sí"
}
def fmt(v):
    return labels.get(v,v)

def select(col, key, title, default):
    options=m["categories"][key]
    return col.selectbox(title,options,index=options.index(default),format_func=fmt,key=key)

def number(col,key,title,default):
    lo,hi=m["ranges"][key]
    return col.number_input(title,min_value=lo,max_value=hi,value=default,step=1,key=key)


def rate_chart(data, category):
    data = data.copy()
    data["Etiqueta"] = data["Tasa (%)"].map(lambda v: f"{v:.1f}".replace(".", ",") + "%")
    top = max(5, float(data["Tasa (%)"].max()) * 1.22)
    base = alt.Chart(data).encode(
        x=alt.X(f"{category}:N", sort=data[category].tolist(),
                axis=alt.Axis(labelAngle=0, labelOverlap=False, labelFontSize=11, title=None)),
        y=alt.Y("Tasa (%):Q", scale=alt.Scale(domain=[0, top]),
                axis=alt.Axis(title="Tasa de reingreso", labelExpr="datum.value + '%'", grid=True)),
        tooltip=[alt.Tooltip(f"{category}:N"), alt.Tooltip("Etiqueta:N",title="Tasa"), alt.Tooltip("size:Q",title="Pacientes")]
    )
    bars = base.mark_bar(color="#0D9488", cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
    labels = base.mark_text(dy=-9, color="#123B4A", fontSize=11, fontWeight=600).encode(text="Etiqueta:N")
    return (bars + labels).properties(height=300).configure_view(stroke=None).configure_axis(gridColor="#DCE5E9", domain=False, tickColor="#DCE5E9")

if page == "Panel general":
    banner("Panel de gestión hospitalaria","Organizá las evaluaciones y el seguimiento posterior al alta.")
    metrics()
    st.button("＋ Nueva evaluación",type="primary",on_click=navigate,args=("Evaluar paciente",))
    st.subheader("Bandeja de seguimiento")
    df=records_df()
    pending=df[df["Estado"]!="Completado"]
    if pending.empty:
        st.info("No hay seguimientos abiertos. Iniciá una evaluación desde el menú lateral.")
    else:
        st.dataframe(pending,hide_index=True,use_container_width=True)
    a,b=st.columns(2)
    with a:
        with st.container(border=True):
            st.subheader("Flujo de trabajo")
            st.write("01 · Evaluar un caso ficticio")
            st.write("02 · Revisar el resultado y registrar prioridad")
            st.write("03 · Programar y completar el seguimiento")
    with b:
        with st.container(border=True):
            st.subheader("Contexto histórico")
            st.metric("Reingreso temprano histórico",f'{m["rate"]*100:.2f}'.replace(".",",")+" %")
            st.caption("Base histórica de EE. UU. (1999–2008). No corresponde a la operación actual.")

elif page == "Evaluar paciente":
    banner("Nueva evaluación","Completá los datos disponibles al momento del alta.")
    st.caption("Los valores iniciales son ilustrativos. No ingreses datos de pacientes reales.")
    with st.form("patient"):
        st.subheader("01 · Perfil y admisión")
        a,b,c=st.columns(3)
        age=a.selectbox("Rango de edad",list(range(5,100,10)),index=7,format_func=lambda x:f"{x-5}–{x+4} años")
        gender=select(b,"gender","Sexo registrado","Female")
        race=select(c,"race_clean","Grupo racial registrado (dataset histórico)","Sin_Dato")
        admission=select(a,"tipo_admision","Tipo de admisión","Emergency")
        discharge=select(b,"destino_alta","Destino del alta","Domicilio")
        source=select(c,"origen_admision","Origen de admisión","Guardia_Emergencia")
        specialty=select(a,"especialidad_agrupada","Especialidad","InternalMedicine")
        diagnosis=select(b,"grupo_diag_1","Diagnóstico principal (grupo)","Diabetes")
        days=number(c,"time_in_hospital","Días de internación",5)
        st.subheader("02 · Historial asistencial")
        a,b,c=st.columns(3)
        outpatient=number(a,"number_outpatient","Consultas ambulatorias previas",0)
        emergency=number(b,"number_emergency","Visitas previas a guardia",0)
        inpatient=number(c,"number_inpatient","Internaciones previas",0)
        st.subheader("03 · Tratamiento y controles")
        a,b,c=st.columns(3)
        labs=number(a,"num_lab_procedures","Procedimientos de laboratorio",40)
        procedures=number(b,"num_procedures","Otros procedimientos",1)
        meds=number(c,"num_medications","Medicamentos totales",15)
        diagnoses=number(a,"number_diagnoses","Cantidad de diagnósticos",6)
        diabetes_meds=number(b,"cant_farmacos_diabetes","Fármacos para diabetes (tipos)",1)
        weight=c.checkbox("Peso registrado")
        a1c=select(a,"A1Cresult_clean","Resultado HbA1c","No_Medido")
        glucose=select(b,"max_glu_serum_clean","Glucemia máxima","No_Medido")
        insulin=select(c,"insulin","Insulina","Steady")
        change=select(a,"change","Cambio de medicación","No")
        diabetes=select(b,"diabetesMed","Medicación para diabetes","Yes")
        submit=st.form_submit_button("Evaluar caso",type="primary",use_container_width=True)
    if submit:
        st.session_state.pop("result",None)
        if diabetes_meds > meds or (insulin != "No" and diabetes_meds == 0) or (diabetes == "No" and diabetes_meds > 0) or (diabetes == "Yes" and diabetes_meds == 0):
            st.error("Revisá la coherencia entre medicamentos totales, fármacos para diabetes e insulina.")
        else:
            total=outpatient+emergency+inpatient
            row=dict(edad_num=age,time_in_hospital=days,num_lab_procedures=labs,num_procedures=procedures,
                num_medications=meds,number_outpatient=outpatient,number_emergency=emergency,number_inpatient=inpatient,
                number_diagnoses=diagnoses,visitas_previas_totales=total,ratio_severidad_previa=round(inpatient/(total+1),4),
                intensidad_tratamiento_diaria=round((labs+procedures+meds)/days,2),cant_farmacos_diabetes=diabetes_meds,
                flag_a1c_medido=int(a1c!="No_Medido"),flag_peso_registrado=int(weight),race_clean=race,gender=gender,
                tipo_admision=admission,destino_alta=discharge,origen_admision=source,especialidad_agrupada=specialty,
                grupo_diag_1=diagnosis,A1Cresult_clean=a1c,max_glu_serum_clean=glucose,insulin=insulin,change=change,diabetesMed=diabetes)
            x=pd.DataFrame([row],columns=m["features"])
            score=float(model.predict_proba(x)[0,list(model.classes_).index(1)])
            predicted=int(model.predict(x)[0])
            st.session_state.result={"score":score,"predicted":predicted,"id":uuid4().hex[:8].upper()}
    if "result" in st.session_state:
        r=st.session_state.result
        with st.container(border=True):
            st.subheader("Resultado de la evaluación")
            a,b=st.columns(2)
            a.metric("Puntaje de riesgo (0–100)",f'{r["score"]*100:.1f}')
            b.metric("Alerta del modelo","Sí" if r["predicted"] else "No")
            st.progress(r["score"])
            st.caption("Puntaje no calibrado: no representa una probabilidad clínica. Una evaluación sin alerta no descarta un reingreso.")
            st.write("La prioridad debe determinarla el equipo asistencial. El sistema no indica tratamientos ni decide el alta.")
            if st.button("Registrar para seguimiento",type="primary"):
                st.session_state.records.append({"Caso":"PAC-"+r["id"],"Fecha":date.today().isoformat(),"Puntaje":round(r["score"]*100,1),"Alerta":"Sí" if r["predicted"] else "No","Prioridad":"Sin revisar","Estado":"Pendiente","Acción":"Por definir","Fecha de contacto":""})
                st.session_state.pop("result",None)
                st.session_state.saved=True
                st.rerun()
    if st.session_state.pop("saved",False):
        st.success("Evaluación registrada. Podés gestionarla desde Seguimientos.")

elif page == "Seguimientos":
    banner("Gestión de seguimientos","Revisá casos, organizá contactos y actualizá su estado.")
    df=records_df()
    if df.empty:
        st.info("Todavía no hay evaluaciones registradas.")
    else:
        a,b=st.columns(2)
        status=a.selectbox("Estado",["Todos","Pendiente","Programado","Completado"])
        search=b.text_input("Buscar código ficticio")
        view=df if status=="Todos" else df[df["Estado"]==status]
        view=view[view["Caso"].str.contains(search,case=False,regex=False)]
        st.dataframe(view,hide_index=True,use_container_width=True)
        st.download_button("Exportar vista CSV",view.to_csv(index=False).encode("utf-8-sig"),"seguimientos.csv","text/csv")
        st.subheader("Actualizar seguimiento")
        case=st.selectbox("Seleccionar caso",df["Caso"])
        record=next(x for x in st.session_state.records if x["Caso"]==case)
        priorities=["Sin revisar","Baja","Media","Alta"]
        statuses=["Pendiente","Programado","Completado"]
        actions=["Por definir","Contacto telefónico","Control ambulatorio","Revisión asistencial","Otro"]
        with st.form("update_"+case):
            a,b=st.columns(2)
            priority=a.selectbox("Prioridad asignada por el equipo",priorities,index=priorities.index(record["Prioridad"]))
            state=b.selectbox("Estado",statuses,index=statuses.index(record["Estado"]))
            action=a.selectbox("Acción",actions,index=actions.index(record["Acción"]))
            contact=b.date_input("Fecha de contacto",value=date.fromisoformat(record["Fecha de contacto"]) if record["Fecha de contacto"] else None)
            if st.form_submit_button("Guardar cambios",type="primary"):
                if state=="Programado" and (contact is None or action=="Por definir"):
                    st.error("Seleccioná una acción y una fecha para programar el seguimiento.")
                else:
                    record.update({"Prioridad":priority,"Estado":state,"Acción":action,"Fecha de contacto":contact.isoformat() if contact else ""})
                    st.rerun()
    st.caption("Los registros son ficticios y se conservan únicamente durante esta sesión.")

elif page == "Indicadores":
    banner("Indicadores de gestión","Monitoreá la actividad de la sesión y consultá los antecedentes históricos.")
    st.subheader("Actividad de demostración")
    metrics()
    df=records_df()
    if not df.empty:
        st.bar_chart(df["Estado"].value_counts())
        st.metric("Cobertura de seguimiento completado",f'{(df["Estado"]=="Completado").mean():.1%}')
    st.divider()
    st.subheader("Población histórica · 1999–2008")
    a,b=st.columns(2)
    a.metric("Pacientes únicos",f'{m["n"]:,}'.replace(",","."))
    b.metric("Tasa histórica de reingreso temprano",f'{m["rate"]*100:.2f}'.replace(".",",")+" %")
    ages=pd.DataFrame(m["age_stats"])
    ages["Edad"]=ages.edad_num.map(lambda x:f"{x-5}–{x+4}")
    ages["Tasa (%)"]=ages["mean"]*100
    prior=pd.DataFrame(m["prior_stats"])
    prior["Internaciones previas"]=prior.grupo.map(lambda x:"4+" if x==4 else str(x))
    prior["Tasa (%)"]=prior["mean"]*100
    a,b=st.columns(2)
    a.subheader("Reingresos por edad")
    a.altair_chart(rate_chart(ages,"Edad"),use_container_width=True)
    b.subheader("Reingresos por internaciones previas")
    b.altair_chart(rate_chart(prior,"Internaciones previas"),use_container_width=True)
    st.caption("Tasas descriptivas, no causales. Los tamaños de grupo pueden diferir.")
    with st.expander("Tamaños de los grupos"):
        st.dataframe(ages[["Edad","size","Tasa (%)"]].rename(columns={"size":"Pacientes"}),hide_index=True)
        st.dataframe(prior[["Internaciones previas","size","Tasa (%)"]].rename(columns={"size":"Pacientes"}),hide_index=True)
    st.subheader("Indicadores propuestos para una futura implementación")
    st.write("Tasa de reingreso a 30 días · Cobertura de seguimiento preventivo · Costos asociados a reingresos.")
    st.caption("Cobertura y costos no están disponibles en el dataset; no se simulan resultados.")

else:
    banner("Centro de ayuda","Información para interpretar los resultados y utilizar el sistema.")
    st.write("Registrá un caso ficticio, evaluá el puntaje y asigná una acción de seguimiento desde el menú lateral.")
    st.info("Los datos operativos se guardan solo en la sesión actual. No ingreses nombres, identificadores reales ni información clínica real.")
    st.subheader("Alcance y limitaciones del motor predictivo")
    st.write("El motor predictivo utiliza datos históricos y requiere validación antes de su uso asistencial.")
    with st.expander("Información técnica del modelo"):
        a,b,c,d=st.columns(4)
        a.metric("ROC-AUC",f'{m["roc_auc"]:.3f}')
        b.metric("PR-AUC (AP)",f'{m["pr_auc"]:.3f}')
        c.metric("Sensibilidad",f'{m["recall"]:.1%}')
        d.metric("Precisión positiva",f'{m["precision"]:.1%}')
        st.dataframe(pd.DataFrame(m["confusion"],index=["Real negativo","Real positivo"],columns=["Pred. negativa","Pred. positiva"]))
    st.write("El modelo tiene capacidad discriminativa limitada y omite parte de los reingresos. El puntaje no está calibrado. Se requiere validación externa, revisión de equidad (incluida la variable racial), calibración y evaluación clínica antes de cualquier uso real.")
    st.markdown("[Fuente: UCI Diabetes 130-US Hospitals (1999–2008)](https://archive.ics.uci.edu/dataset/296/diabetes+130+us+hospitals+for+years+1999+2008)")
