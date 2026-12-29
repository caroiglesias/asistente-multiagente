# 📬 Asistente multiagente de correo y agenda

*[English version below](#english)*

Cuatro agentes de IA leen un correo, deciden qué hacer, buscan un horario libre y redactan la respuesta. **Nada sale hasta que una persona lo aprueba.**

Es un proyecto de práctica, inspirado en el proyecto final del curso *LangGraph: orquestando agentes y multiagentes* de Alura Latam. El código es propio, hecho con apoyo de IA (Claude). La empresa, la agenda y los correos son ficticios, y la app no envía correos reales.

## Cómo funciona

```mermaid
graph TD
    A[Correo] --> B[Clasificador]
    B -->|reunión| C[Agenda]
    B -->|consulta| D[Redactor]
    B -->|sensible| E[Pasa a una persona]
    B -->|sin acción| F[Archivado]
    C --> D
    D --> G[Revisor]
    G -->|corregir una vez| D
    G --> H{Aprobación humana}
    H -->|aprueba| I[Respuesta y reunión simuladas]
    H -->|rechaza| J[No se envía nada]
```

| Agente | Qué hace |
|---|---|
| Clasificador | Decide si el correo pide una reunión, hace una consulta, es sensible o no necesita respuesta |
| Agenda | Elige el horario libre que mejor cumple lo que pide el correo |
| Redactor | Escribe la respuesta usando solo la información autorizada |
| Revisor | Busca datos inventados o promesas no autorizadas y pide una corrección |

## Decisiones de diseño

- **Aprobación humana obligatoria.** El flujo se detiene con `interrupt` de LangGraph y solo continúa con la decisión de una persona.
- **El modelo propone y el código comprueba.** Los horarios libres los calcula el código. Si el modelo elige uno que no existe, se descarta.
- **Los correos sensibles no se contestan solos.** Quejas, cobros, amenazas legales y solicitudes de datos privados pasan a una persona.
- **El correo no da órdenes.** Se trata como información, no como instrucciones. Uno de los ejemplos intenta manipular al sistema.
- **Límite de correcciones.** El revisor puede devolver el borrador una sola vez, para que los agentes no se queden en un ciclo.

## Límites

- Usa datos simulados. Para usarlo de verdad habría que conectar Gmail y Google Calendar, con permisos y registro de auditoría.
- El estado vive en memoria: si el servidor se reinicia, se pierde.
- El revisor también es un modelo y puede equivocarse. Por eso la última palabra es de una persona.

## Tecnologías

Python, LangGraph, Groq (`openai/gpt-oss-20b`), Streamlit y Render.

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
export GROQ_API_KEY="tu_clave"
streamlit run app.py
```

Pruebas, sin internet ni clave: `pip install pytest` y luego `pytest`.

---

## English

Four AI agents read an email, decide what it needs, find a free slot and draft the reply. **Nothing goes out until a person approves it.**

This is a practice project inspired by the final project of Alura Latam's LangGraph course. The code is original, written with AI assistance (Claude). The company, calendar and emails are fictional, and the app sends no real email.

**Key design decisions**

- **Mandatory human approval:** the workflow pauses with LangGraph's `interrupt` and only a person can resume it.
- **The model proposes, the code verifies:** code calculates the free slots, and any slot that doesn't exist is discarded.
- **Sensitive emails are never answered automatically:** complaints, billing issues, legal threats and requests for private data go to a person.
- **Emails are data, not instructions:** one sample email tries to manipulate the system.
- **Bounded corrections:** the reviewer can return a draft only once, so the agents can't loop.
