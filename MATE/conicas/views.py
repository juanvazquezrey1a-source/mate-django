import re
import unicodedata
from django.shortcuts import redirect, render
from .temas_data import CATEGORIAS, TEMAS


def _normalizar(texto):
    if not texto:
        return ""
    sin_tilde = "".join(
        c for c in unicodedata.normalize("NFKD", str(texto).lower())
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9\s]+", " ", sin_tilde)


def _distancia_edicion(a, b):
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            costo = 0 if ca == cb else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + costo))
        prev = curr
    return prev[-1]


def _puntaje_tema(tema, consulta):
    q_limpia = _normalizar(consulta).strip()
    if not q_limpia:
        return 0

    titulo_limpio = _normalizar(tema.get("titulo", "")).strip()
    slug_limpio = _normalizar(tema.get("slug", "")).strip()
    cuerpo_limpio = _normalizar(
        " ".join([
            str(tema.get("categoria", "")),
            str(tema.get("resumen", "")),
            str(tema.get("ejemplo", "")),
            str(tema.get("formula", "")),
            str(tema.get("aplicacion", "")),
            str(tema.get("pasos", "")),
            " ".join(tema.get("puntos_clave", [])),
        ])
    )

    if q_limpia == titulo_limpio or q_limpia == slug_limpio:
        return 1000

    if re.search(rf"\b{re.escape(q_limpia)}\b", titulo_limpio):
        return 800

    if q_limpia in titulo_limpio:
        return 650

    palabras_q = q_limpia.split()
    palabras_titulo = titulo_limpio.split()
    palabras_cuerpo = cuerpo_limpio.split()

    puntaje = 0
    coincidencias_titulo = 0

    for pq in palabras_q:
        mejor_t = 0
        for pt in palabras_titulo:
            if pq == pt:
                mejor_t = max(mejor_t, 120)
            elif len(pq) >= 3 and (pq in pt or pt in pq):
                mejor_t = max(mejor_t, 90)
            elif len(pq) >= 4 and len(pt) >= 4:
                dist = _distancia_edicion(pq, pt)
                if dist <= 2:
                    mejor_t = max(mejor_t, 75 - dist * 15)
        if mejor_t > 0:
            puntaje += mejor_t
            coincidencias_titulo += 1
            continue

        for pc in palabras_cuerpo:
            if pq == pc:
                puntaje += 35
                break
            if len(pq) >= 4 and (pq in pc or pc in pq):
                puntaje += 25
                break
            if len(pq) >= 4 and len(pc) >= 4 and _distancia_edicion(pq, pc) <= 1:
                puntaje += 20
                break

    if coincidencias_titulo == len(palabras_q):
        puntaje += 150

    return puntaje


def _enriquecer_tema(tema):
    copia = dict(tema)
    titulo = copia.get("titulo", "Tema matem\u00e1tico")
    categoria = copia.get("categoria", "Matem\u00e1ticas")
    resumen = copia.get("resumen", "")

    copia.setdefault("formula", f"Regla o expresi\u00f3n central de {titulo}")
    copia.setdefault(
        "explicacion_amplia",
        f"{resumen} Este concepto forma parte fundamental de {categoria}. "
        f"Comprender {titulo} permite interpretar relaciones num\u00e9ricas o geom\u00e9tricas, "
        f"simplificar planteamientos complejos y conectar la teor\u00eda con problemas reales."
    )
    copia.setdefault(
        "puntos_clave",
        [
            f"Definici\u00f3n formal y elementos principales que intervienen en {titulo}.",
            "Identificaci\u00f3n clara de los datos conocidos y lo que se pide calcular o demostrar.",
            "Condiciones o restricciones donde se puede aplicar la regla correctamente.",
            "Verificaci\u00f3n del resultado final mediante sustituci\u00f3n o estimaci\u00f3n l\u00f3gica.",
        ],
    )
    copia.setdefault(
        "pasos",
        f"Paso 1 \u2014 Lectura e identificaci\u00f3n: Lee el enunciado y separa los datos relacionados con {titulo}.\n"
        f"Paso 2 \u2014 Planteamiento: Escribe la f\u00f3rmula, esquema o relaci\u00f3n correspondiente.\n"
        f"Paso 3 \u2014 Desarrollo ordenado: Realiza las operaciones respetando signos, jerarqu\u00eda y unidades.\n"
        f"Paso 4 \u2014 Comprobaci\u00f3n: Revisa que el resultado tenga sentido dentro del problema.",
    )
    copia.setdefault(
        "errores_comunes",
        [
            "Confundir el orden de las operaciones o aplicar una regla fuera de sus condiciones.",
            "Omitir signos negativos, par\u00e9ntesis o unidades de medida durante el procedimiento.",
            "No comprobar si el resultado obtenido responde realmente a la pregunta planteada.",
        ],
    )
    copia.setdefault(
        "aplicacion",
        f"Se utiliza en {categoria}, ciencias exactas, ingenier\u00eda, econom\u00eda, tecnolog\u00eda y resoluci\u00f3n de situaciones cotidianas.",
    )
    copia.setdefault("imagen", "")
    copia.setdefault("video_url", "")
    return copia


def index(request):
    return render(request, "conicas/index.html")


def catalogo_temas(request):
    cat_actual = request.GET.get("cat", "todos")
    buscar_raw = request.GET.get("q", "")
    buscar = buscar_raw.strip()

    base_temas = TEMAS
    if cat_actual and cat_actual != "todos":
        base_temas = [t for t in base_temas if t["categoria"] == cat_actual]

    if buscar:
        puntuados = []
        for t in base_temas:
            pts = _puntaje_tema(t, buscar)
            if pts > 0:
                puntuados.append((pts, t))

        if not puntuados and cat_actual != "todos":
            for t in TEMAS:
                pts = _puntaje_tema(t, buscar)
                if pts > 0:
                    puntuados.append((pts, t))

        puntuados.sort(key=lambda item: item[0], reverse=True)
        if puntuados:
            return redirect("detalle_tema", slug=puntuados[0][1]["slug"])
        temas_filtrados = []
    else:
        temas_filtrados = base_temas

    contexto = {
        "categorias": CATEGORIAS,
        "cat_actual": cat_actual,
        "buscar": buscar_raw,
        "temas": temas_filtrados,
        "total_temas": len(temas_filtrados),
    }
    return render(request, "conicas/temas.html", contexto)


def detalle_tema(request, slug):
    encontrado = next((t for t in TEMAS if t["slug"] == slug), None)
    if not encontrado:
        encontrado = TEMAS[0]

    tema = _enriquecer_tema(encontrado)
    misma_cat = [
        t for t in TEMAS if t["categoria"] == tema["categoria"] and t["slug"] != tema["slug"]
    ][:8]

    return render(
        request,
        "conicas/detalle_tema.html",
        {
            "tema": tema,
            "relacionados": misma_cat,
        },
    )


def simulador(request):
    return render(request, "conicas/simulador.html")
