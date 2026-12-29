"""Pruebas del flujo con un modelo simulado: no usan internet ni la clave de Groq."""
from datetime import datetime

from langgraph.types import Command

from datos import CORREOS, OCUPADO, horarios_libres
from grafo import crear_grafo

H = horarios_libres("es", datetime(2026, 12, 29))


def correr(categoria, numero=0, aprobados=(True,), borrador=None):
    llamadas, votos = [], list(aprobados)

    def llm(agente, sistema, usuario, esquema):
        llamadas.append(agente)
        if agente == "clasificador":
            return {"categoria": categoria, "razon": "x"}
        if agente == "agenda":
            return {"numero": numero}
        if agente == "redactor":
            return {"respuesta": borrador or f"Hola, Mariana. Gracias por escribirnos. Te propongo vernos el {H[0]}. ¿Te queda bien? Estudio Nube"}
        ok = votos.pop(0) if len(votos) > 1 else votos[0]
        return {"aprobado": ok, "observaciones": "" if ok else "dato inventado"}
    g, c = crear_grafo(llm), {"configurable": {"thread_id": "1"}}
    g.invoke({"correo": CORREOS["es"][0], "idioma": "es", "horarios": H}, c)
    return g, c, llamadas


def test_espera_aprobacion_y_luego_ejecuta():
    g, c, _ = correr("reunion")
    s = g.get_state(c)
    assert s.next == ("aprobacion_humana",) and "resultado" not in s.values
    r = g.invoke(Command(resume={"decision": "aprobar", "borrador": "Texto editado"}), c)
    assert r["resultado"] == "reunion_y_respuesta" and r["borrador"] == "Texto editado"


def test_rechazo_no_ejecuta():
    g, c, _ = correr("consulta")
    r = g.invoke(Command(resume={"decision": "rechazar"}), c)
    assert r["resultado"] == "rechazado" and "ejecucion" not in [a for a, _ in r["bitacora"]]


def test_sensible_y_publicidad_no_redactan():
    for categoria, fin in (("sensible", "escalado"), ("sin_accion", "archivado"), ("otra_cosa", "escalado")):
        g, c, llamadas = correr(categoria)
        assert g.get_state(c).values["resultado"] == fin and llamadas == ["clasificador"]


def test_horario_inventado_se_descarta():
    g, c, _ = correr("reunion", numero=999)
    assert g.get_state(c).values["horario"] is None


def test_revisor_pide_una_correccion_y_no_se_cicla():
    _, _, llamadas = correr("consulta", aprobados=(False, True))
    assert llamadas.count("redactor") == 2
    g, c, llamadas = correr("consulta", aprobados=(False,))
    assert llamadas.count("redactor") == 2 and g.get_state(c).values["observaciones"]


def test_borrador_incompleto_se_corrige_o_usa_plantilla():
    # Caso real: el redactor contestó solo con la fecha y el revisor lo aprobó
    for malo in (H[0], "Nos vemos pronto."):
        g, c, llamadas = correr("reunion", borrador=malo)
        e = g.get_state(c).values
        assert llamadas.count("redactor") == 2 and e["observaciones"] == ""
        assert H[0] in e["borrador"] and "Gracias por escribirnos" in e["borrador"]
        assert any("plantilla" in detalle for _, detalle in e["bitacora"])


def test_consulta_incompleta_avisa_a_la_persona():
    g, c, _ = correr("consulta", borrador="4 semanas")
    assert "incompleto" in g.get_state(c).values["observaciones"]


def test_horarios_son_de_la_proxima_semana_y_libres():
    assert H[0].startswith("lunes 04/01/2027") and len(H) == len(set(H))
    assert not any(h.startswith("lunes") and int(h[-5:-3]) in OCUPADO[0] for h in H)


def test_acepta_guiones_y_espacios_especiales():
    raro = H[0].replace(" ", "\u202f").capitalize()
    g, c, _ = correr("reunion", borrador=f"Hola, Mariana. Gracias por escribirnos. Te proponemos esta reunión: {raro}")
    assert g.get_state(c).values["observaciones"] == ""
