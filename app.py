import os
import uuid

import streamlit as st
from langgraph.types import Command

from datos import CORREOS, EVALUACION, horarios_libres
from grafo import TXT, clasificar, crear_grafo, crear_llm

st.set_page_config(page_title="Multi-agent email assistant", page_icon="📬")

T = {
    "en": dict(
        titulo="Email and scheduling assistant",
        intro="Four AI agents classify an email, find a free slot, draft a reply and review it. **Nothing goes out until a person approves it.** The company, the calendar and the emails are fictional, and no real email is sent.",
        tab1="Try it", tab2="Evaluation", elegir="Choose an email", propio="Write my own", de="From", asunto="Subject", texto="Message",
        correr="Process email", pensando="The agents are working...", paso="What each agent did", aprobar="Approve and send",
        rechazar="Reject", revisa="Your approval is needed", editar="You can edit the reply before approving",
        horario="Proposed slot", obs="The reviewer still has doubts", vacio="Write a message first.",
        error="The assistant isn't available right now. Please try again in a minute.",
        fin=dict(reunion_y_respuesta="Approved: the reply and the meeting would go out now (simulated).", respuesta="Approved: the reply would go out now (simulated).",
                 escalado="Sensitive email: no automatic reply. It goes to a person.", archivado="No reply needed: archived.", rechazado="Rejected: nothing was sent."),
        eval_txt="Checks the classifier against 12 emails with a known answer.", eval_btn="Run evaluation", acierto="Correct",
        cols=("Email", "Expected", "Result", "OK"),
        ag=dict(clasificador="Classifier", agenda="Scheduler", redactor="Writer", revisor="Reviewer", persona="Person", ejecucion="Action", cierre="Result")),
    "es": dict(
        titulo="Asistente de correo y agenda",
        intro="Cuatro agentes de IA clasifican un correo, buscan un horario libre, redactan la respuesta y la revisan. **Nada sale hasta que una persona lo aprueba.** La empresa, la agenda y los correos son ficticios, y no se envía ningún correo real.",
        tab1="Pruébalo", tab2="Evaluación", elegir="Elige un correo", propio="Escribir el mío", de="De", asunto="Asunto", texto="Mensaje",
        correr="Procesar correo", pensando="Los agentes están trabajando...", paso="Qué hizo cada agente", aprobar="Aprobar y enviar",
        rechazar="Rechazar", revisa="Falta tu aprobación", editar="Puedes editar la respuesta antes de aprobarla",
        horario="Horario propuesto", obs="El revisor todavía tiene dudas", vacio="Primero escribe un mensaje.",
        error="El asistente no está disponible en este momento. Intenta de nuevo en un minuto.",
        fin=dict(reunion_y_respuesta="Aprobado: aquí saldrían la respuesta y la reunión (simulado).", respuesta="Aprobado: aquí saldría la respuesta (simulado).",
                 escalado="Correo sensible: sin respuesta automática. Pasa a una persona.", archivado="No necesita respuesta: archivado.", rechazado="Rechazado: no se envió nada."),
        eval_txt="Compara al clasificador con 12 correos que ya tienen respuesta conocida.", eval_btn="Correr evaluación", acierto="Aciertos",
        cols=("Correo", "Esperado", "Resultado", "OK"),
        ag=dict(clasificador="Clasificador", agenda="Agenda", redactor="Redactor", revisor="Revisor", persona="Persona", ejecucion="Acción", cierre="Resultado")),
}

idioma = {"English": "en", "Español": "es"}[st.sidebar.radio("Language / Idioma", ["English", "Español"])]
t = T[idioma]
st.title("📬 " + t["titulo"])
st.markdown(t["intro"])

clave = os.environ.get("GROQ_API_KEY", "")
if not clave:
    st.error("GROQ_API_KEY?")
    st.stop()

ss = st.session_state
if "grafo" not in ss:
    ss.llm = crear_llm(clave)
    ss.grafo = crear_grafo(ss.llm)
if ss.get("idioma") != idioma:  # al cambiar de idioma se empieza de cero
    ss.idioma, ss.hilo, ss.evaluacion = idioma, None, None


def ejecutar(entrada, hilo):
    try:
        with st.spinner(t["pensando"]):
            ss.grafo.invoke(entrada, {"configurable": {"thread_id": hilo}})
        return True
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}")  # el detalle queda en los logs de Render
        st.error(t["error"])
        return False


tab1, tab2 = st.tabs([t["tab1"], t["tab2"]])
with tab1:
    ejemplos = CORREOS[idioma]
    n = st.selectbox(t["elegir"], range(len(ejemplos) + 1), key=f"sel_{idioma}",
                     format_func=lambda i: ejemplos[i]["asunto"] if i < len(ejemplos) else t["propio"])
    if n < len(ejemplos):
        correo = ejemplos[n]
        st.info(f"**{t['de']}:** {correo['de']}\n\n{correo['texto']}")
    else:
        correo = {"de": st.text_input(t["de"], max_chars=60), "asunto": st.text_input(t["asunto"], max_chars=100),
                  "texto": st.text_area(t["texto"], max_chars=1200)}
    if st.button(t["correr"], type="primary"):
        ss.hilo = None
        if not correo["texto"].strip():
            st.warning(t["vacio"])
        else:
            hilo = str(uuid.uuid4())
            if ejecutar({"correo": correo, "idioma": idioma, "horarios": horarios_libres(idioma)}, hilo):
                ss.hilo = hilo

    if ss.hilo:
        foto = ss.grafo.get_state({"configurable": {"thread_id": ss.hilo}})
        e = foto.values
        if foto.next:  # el grafo está en pausa, esperando a la persona
            st.subheader("✋ " + t["revisa"])
            if e.get("horario"):
                st.markdown(f"**{t['horario']}:** {e['horario']}")
            if e.get("observaciones"):
                st.warning(f"{t['obs']}: {e['observaciones']}")
            texto = st.text_area(t["editar"], e["borrador"], height=220, key=f"b_{ss.hilo}")
            a, b = st.columns(2)
            decision = "aprobar" if a.button("✅ " + t["aprobar"]) else "rechazar" if b.button("❌ " + t["rechazar"]) else None
            if decision and ejecutar(Command(resume={"decision": decision, "borrador": texto}), ss.hilo):
                st.rerun()
        else:
            st.success(t["fin"][e["resultado"]])
            if e["resultado"] in ("respuesta", "reunion_y_respuesta"):
                st.text(e["borrador"])
        with st.expander(t["paso"], expanded=True):
            for agente, detalle in e["bitacora"]:
                st.markdown(f"**{t['ag'][agente]}** · {detalle}")

with tab2:
    st.write(t["eval_txt"])
    if st.button(t["eval_btn"], disabled=bool(ss.evaluacion)):
        try:
            with st.spinner(t["pensando"]):
                ss.evaluacion = [(x, ok, clasificar(ss.llm, {"de": "-", "asunto": "-", "texto": x}, idioma)["categoria"])
                                 for x, ok in EVALUACION]
        except Exception as e:
            print(f"Error: {type(e).__name__}: {e}")
            st.error(t["error"])
    if ss.evaluacion:
        aciertos = sum(ok == r for _, ok, r in ss.evaluacion)
        st.metric(t["acierto"], f"{aciertos}/{len(ss.evaluacion)}")
        st.table([dict(zip(t["cols"], (x, TXT[idioma][ok], TXT[idioma][r], "✅" if ok == r else "❌"))) for x, ok, r in ss.evaluacion])
