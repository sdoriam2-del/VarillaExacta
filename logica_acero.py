# -*- coding: utf-8 -*-
"""
logica_acero.py  -  VarillaExacta (Grupo 2: Cartilla de acero con traslapos)

Toda la lógica del programa, sin interfaz gráfica. Está organizada en las
cuatro etapas que pide la guía:

    1. LEER      -> leer_csv(), leer_diametros(), leer_parametros(), leer_barras()
    2. VALIDAR   -> dentro de cada función leer_...: cada fila mala se guarda
                    en la lista de errores con su número de fila.
    3. CALCULAR  -> calcular_cartilla(), resumir()
    4. REPORTAR  -> exportar_resultados()

CONVENCIÓN DE UNIDADES (todo en enteros para no tener errores de decimales):
    - Longitudes en milímetros (mm)       ej.: 12 m   -> 12000
    - Masa por metro en gramos/metro (g/m) ej.: 1,552 kg/m -> 1552
    - Peso: mm x g/m = miligramos (mg). Se convierte a kg SOLO al mostrar.
"""

import csv
from pathlib import Path

# ---------------------------------------------------------------------------
# Columnas que debe traer cada archivo CSV
# ---------------------------------------------------------------------------
COLUMNAS_BARRAS = ["elemento", "marca", "diametro", "cantidad",
                   "longitud_recta_mm", "ganchos"]
COLUMNAS_DIAMETROS = ["diametro", "masa_g_m", "gancho_mm", "traslapo_mm"]
COLUMNAS_PARAMETROS = ["parametro", "valor"]

MAX_GANCHOS = 2          # Regla del enunciado: máximo dos ganchos por barra


# ===========================================================================
# ETAPA 1: LEER
# ===========================================================================
def leer_csv(ruta):
    """Lee un CSV separado por punto y coma.

    Devuelve (encabezados, filas). Cada fila es un diccionario y además trae
    la clave "_fila" con el número de línea en el archivo (el encabezado es
    la fila 1), para poder reportar errores como los ve el usuario en Excel.

    Excel en español guarda a veces en UTF-8 y a veces en ANSI (cp1252):
    se intenta primero UTF-8 y, si falla, cp1252.
    """
    ruta = Path(ruta)
    if not ruta.exists():
        raise ValueError(f"No se encontró el archivo {ruta.name}.")

    for codificacion in ("utf-8-sig", "cp1252"):
        try:
            with open(ruta, newline="", encoding=codificacion) as f:
                lector = csv.DictReader(f, delimiter=";")
                # Encabezados en minúscula y sin espacios sobrantes
                encabezados = [(c or "").strip().lower() for c in (lector.fieldnames or [])]
                lector.fieldnames = encabezados
                filas = []
                for numero, fila in enumerate(lector, start=2):
                    limpia = {}
                    for clave, valor in fila.items():
                        if clave is None:          # columnas de más en la fila
                            continue
                        limpia[clave] = (valor or "").strip()
                    # Saltar filas totalmente vacías (Excel a veces las deja)
                    if all(v == "" for v in limpia.values()):
                        continue
                    limpia["_fila"] = numero
                    filas.append(limpia)
                return encabezados, filas
        except UnicodeDecodeError:
            continue
    raise ValueError(f"No se pudo leer {ruta.name}: la codificación del archivo no es reconocida.")


def revisar_columnas(encabezados, requeridas, nombre_archivo):
    """Lanza ValueError con un mensaje claro si faltan columnas."""
    faltan = [c for c in requeridas if c not in encabezados]
    if faltan:
        if len(encabezados) <= 1:
            pista = (" Revise que el archivo esté separado por punto y coma (;)"
                     " y no por comas.")
        else:
            pista = ""
        raise ValueError(f"Al archivo {nombre_archivo} le faltan las columnas: "
                         f"{', '.join(faltan)}.{pista}")


def a_entero(texto):
    """Convierte un texto en entero. Devuelve None si no es un entero válido.

    "12" -> 12      "12,0" -> None (no se aceptan decimales)
    ""   -> None    "#5"   -> None
    """
    try:
        return int(texto)
    except (ValueError, TypeError):
        return None


def a_decimal(texto):
    """Convierte "3,5" o "3.5" en 3.5. Devuelve None si no es un número."""
    try:
        return float(texto.replace(",", "."))
    except (ValueError, AttributeError):
        return None


# ===========================================================================
# ETAPA 2: VALIDAR (cada lector valida sus propias filas)
# ===========================================================================
def leer_parametros(ruta):
    """Lee parametros.csv.

    Debe traer al menos:
        longitud_comercial_mm ; 12000
        desperdicio_pct       ; 3
    Devuelve (parametros, errores). Si hay errores, parametros es None.
    """
    encabezados, filas = leer_csv(ruta)
    revisar_columnas(encabezados, COLUMNAS_PARAMETROS, "parametros.csv")

    errores = []
    valores = {}
    for fila in filas:
        nombre = fila["parametro"].lower()
        if nombre in valores:
            errores.append(error("parametros.csv", fila["_fila"],
                                 f"El parámetro '{nombre}' está repetido."))
        valores[nombre] = (fila["valor"], fila["_fila"])

    parametros = {}

    # Longitud comercial: entero positivo en mm
    if "longitud_comercial_mm" not in valores:
        errores.append(error("parametros.csv", "-", "Falta el parámetro longitud_comercial_mm."))
    else:
        texto, fila = valores["longitud_comercial_mm"]
        lc = a_entero(texto)
        if lc is None or lc <= 0:
            errores.append(error("parametros.csv", fila,
                                 f"La longitud comercial '{texto}' debe ser un entero positivo en mm."))
        else:
            parametros["longitud_comercial_mm"] = lc

    # Desperdicio: porcentaje entre 0 y 100 (se escribe 3, no 0,03)
    if "desperdicio_pct" not in valores:
        errores.append(error("parametros.csv", "-", "Falta el parámetro desperdicio_pct."))
    else:
        texto, fila = valores["desperdicio_pct"]
        d = a_decimal(texto)
        if d is None or d < 0 or d > 100:
            errores.append(error("parametros.csv", fila,
                                 f"El desperdicio '{texto}' debe ser un porcentaje entre 0 y 100 (ej.: 3)."))
        else:
            parametros["desperdicio_pct"] = d

    if errores:
        return None, errores
    return parametros, errores


def leer_diametros(ruta, longitud_comercial=None):
    """Lee diametros.csv y devuelve (tabla, errores).

    tabla es un diccionario:  {5: {"masa_g_m": 1552, "gancho_mm": 250, "traslapo_mm": 800}, ...}
    El diámetro se escribe como número de barra: 3, 4, 5... (sin "#" ni "N").
    """
    encabezados, filas = leer_csv(ruta)
    revisar_columnas(encabezados, COLUMNAS_DIAMETROS, "diametros.csv")

    tabla = {}
    errores = []
    for fila in filas:
        n = fila["_fila"]
        diam = a_entero(fila["diametro"])
        masa = a_entero(fila["masa_g_m"])
        gancho = a_entero(fila["gancho_mm"])
        traslapo = a_entero(fila["traslapo_mm"])

        problemas = []
        if diam is None or diam <= 0:
            problemas.append(f"diámetro '{fila['diametro']}' no válido (use solo el número: 3, 4, 5...)")
        if masa is None or masa <= 0:
            problemas.append(f"masa '{fila['masa_g_m']}' debe ser un entero positivo en g/m")
        if gancho is None or gancho < 0:
            problemas.append(f"gancho '{fila['gancho_mm']}' debe ser un entero en mm, 0 o mayor")
        if traslapo is None or traslapo < 0:
            problemas.append(f"traslapo '{fila['traslapo_mm']}' debe ser un entero en mm, 0 o mayor")
        elif longitud_comercial is not None and traslapo >= longitud_comercial:
            problemas.append("el traslapo no puede ser igual o mayor que la longitud comercial")

        if problemas:
            errores.append(error("diametros.csv", n, "; ".join(problemas).capitalize() + "."))
            continue
        if diam in tabla:
            errores.append(error("diametros.csv", n,
                                 f"El diámetro N.º {diam} está repetido; se usa la primera fila."))
            continue
        tabla[diam] = {"masa_g_m": masa, "gancho_mm": gancho, "traslapo_mm": traslapo}

    return tabla, errores


def leer_barras(ruta):
    """Lee barras.csv y devuelve (barras_validas, errores).

    Cada barra válida es un diccionario con los datos ya convertidos a entero.
    Las filas con errores NO se calculan y quedan en la lista de errores.
    """
    encabezados, filas = leer_csv(ruta)
    revisar_columnas(encabezados, COLUMNAS_BARRAS, "barras.csv")

    barras = []
    errores = []
    vistas = set()   # pares (elemento, marca) ya leídos, para detectar repetidos

    for fila in filas:
        n = fila["_fila"]
        elemento = fila["elemento"].upper()
        marca = fila["marca"].upper()
        diam = a_entero(fila["diametro"])
        cantidad = a_entero(fila["cantidad"])
        recta = a_entero(fila["longitud_recta_mm"])
        ganchos = a_entero(fila["ganchos"])

        problemas = []
        if elemento == "":
            problemas.append("falta el elemento")
        if marca == "":
            problemas.append("falta la marca")
        if diam is None or diam <= 0:
            problemas.append(f"diámetro '{fila['diametro']}' no válido (use solo el número: 3, 4, 5...)")
        if cantidad is None or cantidad < 1:
            problemas.append(f"cantidad '{fila['cantidad']}' debe ser un entero de 1 o más")
        if recta is None or recta <= 0:
            problemas.append(f"longitud recta '{fila['longitud_recta_mm']}' debe ser un entero positivo en mm")
        if ganchos is None or ganchos < 0 or ganchos > MAX_GANCHOS:
            problemas.append(f"ganchos '{fila['ganchos']}' debe ser 0, 1 o 2")

        if problemas:
            errores.append(error("barras.csv", n, "; ".join(problemas).capitalize() + "."))
            continue

        clave = (elemento, marca)
        if clave in vistas:
            errores.append(error("barras.csv", n,
                                 f"La marca {marca} está repetida en el elemento {elemento}; "
                                 "esta fila no se calcula."))
            continue
        vistas.add(clave)

        barras.append({"fila": n, "elemento": elemento, "marca": marca,
                       "diametro": diam, "cantidad": cantidad,
                       "longitud_recta_mm": recta, "ganchos": ganchos})
    return barras, errores


def error(archivo, fila, mensaje):
    """Un error es un diccionario sencillo; así se muestra y se exporta igual."""
    return {"archivo": archivo, "fila": fila, "mensaje": mensaje}


# ===========================================================================
# ETAPA 3: CALCULAR
# ===========================================================================
def calcular_tramos(longitud, longitud_comercial, traslapo):
    """Número de tramos de una barra.

    Regla del enunciado:
      - Si longitud <= longitud comercial: 1 tramo (12.000 mm exactos = 1 tramo).
      - Si la supera: techo((longitud - traslapo) / (longitud comercial - traslapo)).
    El techo se hace con enteros:  techo(a / b) = -(-a // b)
    """
    if longitud <= longitud_comercial:
        return 1
    return -(-(longitud - traslapo) // (longitud_comercial - traslapo))


def calcular_cartilla(barras, tabla_diametros, parametros):
    """Calcula cada barra. Devuelve (calculadas, pendientes).

    Para cada barra:
      longitud barra = recta + ganchos x gancho del diámetro
      tramos         = calcular_tramos(...)
      longitud total = longitud barra + (tramos - 1) x traslapo
      peso (mg)      = longitud total (mm) x cantidad x masa (g/m)
    Una barra cuyo diámetro no está en la tabla queda PENDIENTE (sin peso).
    """
    lc = parametros["longitud_comercial_mm"]
    calculadas = []
    pendientes = []

    for b in barras:
        datos = tabla_diametros.get(b["diametro"])
        if datos is None:
            pendientes.append(error("barras.csv", b["fila"],
                                    f"Barra {b['elemento']}-{b['marca']}: el diámetro N.º {b['diametro']} "
                                    "no está en la tabla de diámetros. Queda pendiente, sin peso."))
            continue

        longitud_barra = b["longitud_recta_mm"] + b["ganchos"] * datos["gancho_mm"]
        tramos = calcular_tramos(longitud_barra, lc, datos["traslapo_mm"])
        longitud_total = longitud_barra + (tramos - 1) * datos["traslapo_mm"]
        peso_mg = longitud_total * b["cantidad"] * datos["masa_g_m"]

        resultado = dict(b)   # copia de la barra + los resultados
        resultado.update({"longitud_barra_mm": longitud_barra,
                          "tramos": tramos,
                          "longitud_total_mm": longitud_total,
                          "metros_mm": longitud_total * b["cantidad"],
                          "peso_mg": peso_mg})
        calculadas.append(resultado)

    return calculadas, pendientes


def resumir(calculadas, parametros):
    """Resumen por diámetro, por elemento y pedido total con desperdicio."""
    lc = parametros["longitud_comercial_mm"]

    por_diametro = {}
    por_elemento = {}
    for c in calculadas:
        for grupo, clave in ((por_diametro, c["diametro"]), (por_elemento, c["elemento"])):
            if clave not in grupo:
                grupo[clave] = {"metros_mm": 0, "peso_mg": 0}
            grupo[clave]["metros_mm"] += c["metros_mm"]
            grupo[clave]["peso_mg"] += c["peso_mg"]

    # Varillas comerciales equivalentes = techo(metros / longitud comercial)
    for datos in por_diametro.values():
        datos["varillas"] = -(-datos["metros_mm"] // lc)

    total_mm = sum(d["metros_mm"] for d in por_diametro.values())
    total_mg = sum(d["peso_mg"] for d in por_diametro.values())
    total_varillas = sum(d["varillas"] for d in por_diametro.values())
    pedido_kg = mg_a_kg(total_mg) * (1 + parametros["desperdicio_pct"] / 100)

    return {"por_diametro": dict(sorted(por_diametro.items())),
            "por_elemento": dict(sorted(por_elemento.items())),
            "total_metros_mm": total_mm,
            "total_peso_mg": total_mg,
            "total_varillas": total_varillas,
            "desperdicio_pct": parametros["desperdicio_pct"],
            "pedido_kg": pedido_kg}


# ===========================================================================
# Conversión y formato (solo para MOSTRAR: aquí se redondea)
# ===========================================================================
def mg_a_kg(mg):
    return mg / 1_000_000


def fmt(numero, decimales=2):
    """Formato colombiano: 1.234,56  (punto de miles, coma decimal).
    Redondeo hacia arriba en el 5 (103,605 -> 103,61)."""
    from decimal import Decimal, ROUND_HALF_UP
    q = Decimal(1).scaleb(-decimales) if decimales > 0 else Decimal(1)
    valor = Decimal(str(numero)).quantize(q, rounding=ROUND_HALF_UP)
    texto = f"{valor:,.{decimales}f}"                 # 1,234.56
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_kg(mg):
    return fmt(mg_a_kg(mg), 2)


def fmt_m(mm):
    return fmt(mm / 1000, 1)


# ===========================================================================
# Tablas listas para mostrar o exportar (lista de filas de texto)
# ===========================================================================
ENCABEZADO_CARTILLA = ["Elemento", "Marca", "Barra", "Cantidad", "Recta (mm)", "Ganchos",
                       "Long. barra (mm)", "Tramos", "Long. total (mm)", "Peso (kg)"]
ENCABEZADO_DIAMETRO = ["Barra", "Metros", "Kilos", "Varillas comerciales"]
ENCABEZADO_ELEMENTO = ["Elemento", "Metros", "Kilos"]
ENCABEZADO_ERRORES = ["Archivo", "Fila", "Mensaje"]


def filas_cartilla(calculadas):
    return [[c["elemento"], c["marca"], f"N.º {c['diametro']}", c["cantidad"],
             c["longitud_recta_mm"], c["ganchos"], c["longitud_barra_mm"],
             c["tramos"], c["longitud_total_mm"], fmt_kg(c["peso_mg"])]
            for c in calculadas]


def filas_resumen_diametro(resumen):
    filas = [[f"N.º {d}", fmt_m(v["metros_mm"]), fmt_kg(v["peso_mg"]), v["varillas"]]
             for d, v in resumen["por_diametro"].items()]
    filas.append(["TOTAL", fmt_m(resumen["total_metros_mm"]),
                  fmt_kg(resumen["total_peso_mg"]), resumen["total_varillas"]])
    filas.append([f"PEDIDO (+{fmt(resumen['desperdicio_pct'], 1)} % desperdicio)", "",
                  fmt(resumen["pedido_kg"], 2), ""])
    return filas


def filas_resumen_elemento(resumen):
    return [[e, fmt_m(v["metros_mm"]), fmt_kg(v["peso_mg"])]
            for e, v in resumen["por_elemento"].items()]


def filas_errores(errores):
    return [[e["archivo"], e["fila"], e["mensaje"]] for e in errores]


# ===========================================================================
# ETAPA 4: REPORTAR (exportar a CSV)
# ===========================================================================
def escribir_csv(ruta, encabezado, filas):
    # utf-8-sig: Excel abre bien las tildes. Punto y coma: Excel en español.
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(encabezado)
        w.writerows(filas)


def exportar_resultados(carpeta, calculadas, resumen, errores):
    """Guarda 4 archivos en la carpeta elegida y devuelve sus nombres."""
    carpeta = Path(carpeta)
    archivos = {
        "cartilla_calculada.csv": (ENCABEZADO_CARTILLA, filas_cartilla(calculadas)),
        "resumen_por_diametro.csv": (ENCABEZADO_DIAMETRO, filas_resumen_diametro(resumen)),
        "resumen_por_elemento.csv": (ENCABEZADO_ELEMENTO, filas_resumen_elemento(resumen)),
        "errores_y_pendientes.csv": (ENCABEZADO_ERRORES, filas_errores(errores)),
    }
    for nombre, (encabezado, filas) in archivos.items():
        escribir_csv(carpeta / nombre, encabezado, filas)
    return list(archivos)


# ===========================================================================
# Todo el proceso en una sola función (la usan la interfaz y las pruebas)
# ===========================================================================
def procesar(ruta_barras, ruta_diametros, ruta_parametros):
    """Ejecuta leer -> validar -> calcular. Devuelve un diccionario con todo.

    Si los parámetros o la tabla de diámetros tienen errores graves, no se
    calcula nada y se informa el motivo (no tiene sentido calcular con una
    tabla de referencia equivocada).
    """
    parametros, err_param = leer_parametros(ruta_parametros)
    if parametros is None:
        return {"ok": False, "errores": err_param, "calculadas": [], "resumen": None}

    tabla, err_diam = leer_diametros(ruta_diametros, parametros["longitud_comercial_mm"])
    if err_diam:
        return {"ok": False, "errores": err_param + err_diam, "calculadas": [], "resumen": None}

    barras, err_barras = leer_barras(ruta_barras)
    calculadas, pendientes = calcular_cartilla(barras, tabla, parametros)
    resumen = resumir(calculadas, parametros)

    return {"ok": True,
            "errores": err_param + err_diam + err_barras + pendientes,
            "pendientes": pendientes,
            "calculadas": calculadas,
            "resumen": resumen}
