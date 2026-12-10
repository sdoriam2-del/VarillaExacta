# -*- coding: utf-8 -*-
"""
app.py  -  Interfaz gráfica de VarillaExacta (Grupo 2: Cartilla de acero).

Esta parte SOLO maneja la ventana: botones, tablas y mensajes.
Todos los cálculos y validaciones están en logica_acero.py.

Ejecutar:  python app.py
"""

import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import customtkinter as ctk

import logica_acero as la

NOMBRE_STARTUP = "VarillaExacta"
PROPOSITO = "Cartilla de acero con traslapos: longitudes, pesos y pedido por diámetro"


def carpeta_programa():
    """Carpeta donde está el programa (sirve igual en .py y en .exe)."""
    if getattr(sys, "frozen", False):          # cuando corre como .exe
        return Path(sys.executable).parent
    return Path(__file__).parent


class Aplicacion(ctk.CTk):

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        self.title(f"{NOMBRE_STARTUP} - Cartilla de acero")
        self.geometry("1100x720")
        self.minsize(900, 600)

        # Rutas de los tres archivos y último resultado calculado
        self.rutas = {"barras": None, "diametros": None, "parametros": None}
        self.resultado = None

        self.crear_encabezado()
        self.crear_zona_datos()
        self.crear_zona_acciones()
        self.crear_pestanas()
        self.mensaje("Cargue los tres archivos CSV o use «Cargar datos de ejemplo».")

    # ------------------------------------------------------------------ ventana
    def crear_encabezado(self):
        marco = ctk.CTkFrame(self, fg_color="#1F3A5F", corner_radius=0)
        marco.pack(fill="x")
        ctk.CTkLabel(marco, text=NOMBRE_STARTUP, text_color="white",
                     font=ctk.CTkFont(size=26, weight="bold")).pack(anchor="w", padx=20, pady=(12, 0))
        ctk.CTkLabel(marco, text=PROPOSITO, text_color="#DCE6F2",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", padx=20, pady=(0, 12))

    def crear_zona_datos(self):
        marco = ctk.CTkFrame(self)
        marco.pack(fill="x", padx=15, pady=(12, 6))
        ctk.CTkLabel(marco, text="1. Datos de entrada (archivos CSV separados por punto y coma)",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, columnspan=3,
                                                                    sticky="w", padx=10, pady=(8, 4))
        self.etiquetas_archivo = {}
        textos = {"barras": "Cargar barras.csv",
                  "diametros": "Cargar diametros.csv",
                  "parametros": "Cargar parametros.csv"}
        for i, (clave, texto) in enumerate(textos.items(), start=1):
            ctk.CTkButton(marco, text=texto, width=200,
                          command=lambda c=clave: self.cargar_archivo(c)).grid(row=i, column=0, padx=10, pady=3, sticky="w")
            etiqueta = ctk.CTkLabel(marco, text="(sin cargar)", text_color="gray40")
            etiqueta.grid(row=i, column=1, sticky="w", padx=5)
            self.etiquetas_archivo[clave] = etiqueta
        ctk.CTkButton(marco, text="Cargar datos de ejemplo", width=200, fg_color="gray45",
                      hover_color="gray35", command=self.cargar_ejemplo).grid(row=1, column=2, padx=10, sticky="e")
        marco.grid_columnconfigure(1, weight=1)

    def crear_zona_acciones(self):
        marco = ctk.CTkFrame(self)
        marco.pack(fill="x", padx=15, pady=6)
        ctk.CTkLabel(marco, text="2. Acciones", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=10, pady=8)
        ctk.CTkButton(marco, text="Validar", width=130, command=self.validar).pack(side="left", padx=5)
        ctk.CTkButton(marco, text="Calcular", width=130, command=self.calcular).pack(side="left", padx=5)
        ctk.CTkButton(marco, text="Exportar", width=130, fg_color="#2E7D32",
                      hover_color="#1B5E20", command=self.exportar).pack(side="left", padx=5)
        self.etiqueta_mensaje = ctk.CTkLabel(marco, text="", anchor="w", wraplength=550, justify="left")
        self.etiqueta_mensaje.pack(side="left", padx=15, fill="x", expand=True)

    def crear_pestanas(self):
        estilo = ttk.Style()
        estilo.configure("Treeview", rowheight=26, font=("Segoe UI", 10))
        estilo.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        self.pestanas = ctk.CTkTabview(self)
        self.pestanas.pack(fill="both", expand=True, padx=15, pady=(6, 15))
        for nombre in ("Vista previa", "Cartilla calculada", "Resumen", "Errores y pendientes"):
            self.pestanas.add(nombre)

        self.tabla_previa = self.crear_tabla(self.pestanas.tab("Vista previa"))
        self.tabla_cartilla = self.crear_tabla(self.pestanas.tab("Cartilla calculada"))
        self.tabla_errores = self.crear_tabla(self.pestanas.tab("Errores y pendientes"))

        pestana_resumen = self.pestanas.tab("Resumen")
        ctk.CTkLabel(pestana_resumen, text="Resumen por diámetro y pedido",
                     font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        self.tabla_diametro = self.crear_tabla(pestana_resumen, alto=7)
        ctk.CTkLabel(pestana_resumen, text="Resumen por elemento",
                     font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(10, 0))
        self.tabla_elemento = self.crear_tabla(pestana_resumen, alto=6)

    def crear_tabla(self, contenedor, alto=None):
        """Crea una tabla (Treeview) con barra de desplazamiento."""
        marco = tk.Frame(contenedor)
        marco.pack(fill="both", expand=(alto is None))
        tabla = ttk.Treeview(marco, show="headings", height=alto or 10)
        barra_v = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        barra_h = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=barra_v.set, xscrollcommand=barra_h.set)
        tabla.grid(row=0, column=0, sticky="nsew")
        barra_v.grid(row=0, column=1, sticky="ns")
        barra_h.grid(row=1, column=0, sticky="ew")
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)
        return tabla

    def llenar_tabla(self, tabla, encabezado, filas):
        tabla.delete(*tabla.get_children())
        columnas = [f"c{i}" for i in range(len(encabezado))]
        tabla["columns"] = columnas
        for col, titulo in zip(columnas, encabezado):
            tabla.heading(col, text=titulo)
            ancho = 600 if titulo == "Mensaje" else 120
            tabla.column(col, width=ancho, anchor="w" if titulo == "Mensaje" else "center")
        for fila in filas:
            tabla.insert("", "end", values=fila)

    def mensaje(self, texto, tipo="info"):
        colores = {"info": "gray20", "ok": "#2E7D32", "error": "#C62828"}
        self.etiqueta_mensaje.configure(text=texto, text_color=colores[tipo])

    # ------------------------------------------------------------- acciones
    def cargar_archivo(self, clave):
        ruta = filedialog.askopenfilename(title=f"Seleccione {clave}.csv",
                                          filetypes=[("Archivos CSV", "*.csv")])
        if ruta:
            self.asignar_archivo(clave, Path(ruta))

    def cargar_ejemplo(self):
        carpeta = carpeta_programa() / "datos_ejemplo"
        if not carpeta.exists():
            self.mostrar_error("No se encontró la carpeta «datos_ejemplo» junto al programa.")
            return
        for clave in self.rutas:
            self.asignar_archivo(clave, carpeta / f"{clave}.csv")

    def asignar_archivo(self, clave, ruta):
        """Guarda la ruta y muestra el contenido del archivo en la vista previa."""
        try:
            encabezados, filas = la.leer_csv(ruta)
        except ValueError as e:
            self.mostrar_error(str(e))
            return
        except Exception:
            self.mostrar_error(f"No se pudo abrir {ruta.name}. Verifique que no esté abierto en Excel.")
            return
        self.rutas[clave] = ruta
        self.resultado = None
        self.etiquetas_archivo[clave].configure(text=f"{ruta.name}  ({len(filas)} filas)", text_color="gray10")
        self.llenar_tabla(self.tabla_previa, ["Fila"] + encabezados,
                          [[f["_fila"]] + [f.get(c, "") for c in encabezados] for f in filas])
        self.pestanas.set("Vista previa")
        self.mensaje(f"Archivo {ruta.name} cargado.", "ok")

    def ejecutar_proceso(self):
        """Corre la lógica. Devuelve el resultado o None si no se pudo."""
        faltan = [f"{c}.csv" for c, r in self.rutas.items() if r is None]
        if faltan:
            self.mostrar_error("Falta cargar: " + ", ".join(faltan) + ".")
            return None
        try:
            return la.procesar(self.rutas["barras"], self.rutas["diametros"], self.rutas["parametros"])
        except ValueError as e:                 # errores de formato ya explicados
            self.mostrar_error(str(e))
        except Exception:                       # nunca mostrar el error técnico
            self.mostrar_error("Ocurrió un problema inesperado al leer los archivos. "
                               "Revise que sean CSV separados por punto y coma.")
        return None

    def validar(self):
        r = self.ejecutar_proceso()
        if r is None:
            return
        self.llenar_tabla(self.tabla_errores, la.ENCABEZADO_ERRORES, la.filas_errores(r["errores"]))
        if r["errores"]:
            self.pestanas.set("Errores y pendientes")
            self.mensaje(f"Se encontraron {len(r['errores'])} problemas. Revise la pestaña «Errores y pendientes».", "error")
        else:
            self.mensaje("Los datos están correctos. Ya puede calcular.", "ok")

    def calcular(self):
        r = self.ejecutar_proceso()
        if r is None:
            return
        self.llenar_tabla(self.tabla_errores, la.ENCABEZADO_ERRORES, la.filas_errores(r["errores"]))
        if not r["ok"]:
            self.resultado = None
            self.pestanas.set("Errores y pendientes")
            self.mensaje("No se puede calcular: corrija primero la tabla de diámetros o los parámetros.", "error")
            return

        self.resultado = r
        self.llenar_tabla(self.tabla_cartilla, la.ENCABEZADO_CARTILLA, la.filas_cartilla(r["calculadas"]))
        self.llenar_tabla(self.tabla_diametro, la.ENCABEZADO_DIAMETRO, la.filas_resumen_diametro(r["resumen"]))
        self.llenar_tabla(self.tabla_elemento, la.ENCABEZADO_ELEMENTO, la.filas_resumen_elemento(r["resumen"]))
        self.pestanas.set("Cartilla calculada")

        total = la.fmt_kg(r["resumen"]["total_peso_mg"])
        pedido = la.fmt(r["resumen"]["pedido_kg"])
        texto = f"Calculadas {len(r['calculadas'])} marcas. Total {total} kg; pedido {pedido} kg."
        if r["errores"]:
            texto += f" Atención: {len(r['errores'])} filas con errores o pendientes."
            self.mensaje(texto, "error")
        else:
            self.mensaje(texto, "ok")

    def exportar(self):
        if self.resultado is None:
            self.mostrar_error("Primero presione «Calcular».")
            return
        carpeta = filedialog.askdirectory(title="Seleccione la carpeta donde guardar los resultados")
        if not carpeta:
            return
        try:
            nombres = la.exportar_resultados(carpeta, self.resultado["calculadas"],
                                             self.resultado["resumen"], self.resultado["errores"])
        except PermissionError:
            self.mostrar_error("No se pudo guardar: cierre los archivos de resultados si están abiertos en Excel.")
            return
        except Exception:
            self.mostrar_error("No se pudo guardar en esa carpeta. Elija otra.")
            return
        self.mensaje("Resultados guardados en " + carpeta, "ok")
        messagebox.showinfo(NOMBRE_STARTUP, "Se guardaron los archivos:\n\n" + "\n".join(nombres))

    def mostrar_error(self, texto):
        self.mensaje(texto, "error")
        messagebox.showwarning(NOMBRE_STARTUP, texto)


if __name__ == "__main__":
    Aplicacion().mainloop()
