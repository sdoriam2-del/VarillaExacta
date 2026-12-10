# -*- coding: utf-8 -*-
"""
pruebas.py  -  Pruebas automáticas de VarillaExacta.

Ejecutar desde la carpeta del proyecto:
    python pruebas.py

Cada prueba usa una carpeta de pruebas/ y compara con el resultado que se
calculó A MANO (ver COMENTARIOS.txt). Si todo está bien, al final dice "OK".
"""

import unittest
from pathlib import Path

from logica_acero import procesar, fmt_kg, fmt_m, fmt

CARPETA = Path(__file__).parent / "pruebas"


def correr(nombre):
    c = CARPETA / nombre
    return procesar(c / "barras.csv", c / "diametros.csv", c / "parametros.csv")


def por_marca(resultado):
    return {(b["elemento"], b["marca"]): b for b in resultado["calculadas"]}


class PruebasCartilla(unittest.TestCase):

    def test_1_normal_viga_V101(self):
        r = correr("1_normal")
        b = por_marca(r)
        self.assertEqual(r["errores"], [])
        # Marca A: 5.000 + 2 x 250 = 5.500 mm, 1 tramo, 34,14 kg
        self.assertEqual(b[("V-101", "A")]["longitud_barra_mm"], 5500)
        self.assertEqual(b[("V-101", "A")]["tramos"], 1)
        self.assertEqual(fmt_kg(b[("V-101", "A")]["peso_mg"]), "34,14")
        # Marca B: 14.000 > 12.000 -> 2 tramos, 14.800 mm, 45,94 kg
        self.assertEqual(b[("V-101", "B")]["tramos"], 2)
        self.assertEqual(b[("V-101", "B")]["longitud_total_mm"], 14800)
        self.assertEqual(fmt_kg(b[("V-101", "B")]["peso_mg"]), "45,94")
        # Marca E: 1.200 + 2 x 100 = 1.400 mm, 23,52 kg
        self.assertEqual(fmt_kg(b[("V-101", "E")]["peso_mg"]), "23,52")
        # Resumen por diámetro
        res = r["resumen"]
        self.assertEqual(fmt_m(res["por_diametro"][3]["metros_mm"]), "42,0")
        self.assertEqual(fmt_kg(res["por_diametro"][3]["peso_mg"]), "23,52")
        self.assertEqual(res["por_diametro"][3]["varillas"], 4)
        self.assertEqual(fmt_m(res["por_diametro"][5]["metros_mm"]), "51,6")
        self.assertEqual(fmt_kg(res["por_diametro"][5]["peso_mg"]), "80,08")
        self.assertEqual(res["por_diametro"][5]["varillas"], 5)
        self.assertEqual(fmt_m(res["total_metros_mm"]), "93,6")
        self.assertEqual(fmt_kg(res["total_peso_mg"]), "103,60")
        self.assertEqual(res["total_varillas"], 9)
        # Pedido con 3 % de desperdicio: 103,60 x 1,03 = 106,71 kg
        self.assertEqual(fmt(res["pedido_kg"]), "106,71")

    def test_2_limite_12000_exactos(self):
        r = correr("2_limite")
        b = por_marca(r)
        self.assertEqual(r["errores"], [])
        self.assertEqual(b[("Z-1", "A")]["tramos"], 1)            # 12.000 recta
        self.assertEqual(b[("Z-1", "B")]["longitud_barra_mm"], 12000)
        self.assertEqual(b[("Z-1", "B")]["tramos"], 1)            # 11.500 + 2 ganchos = 12.000
        self.assertEqual(b[("Z-1", "C")]["tramos"], 2)            # 12.001 -> ya necesita traslapo
        self.assertEqual(b[("Z-1", "C")]["longitud_total_mm"], 12801)

    def test_3_datos_invalidos(self):
        r = correr("3_invalido")
        filas_con_error = sorted(e["fila"] for e in r["errores"])
        # Filas 2 a 7 tienen errores (cantidad 0, longitud negativa, 3 ganchos,
        # "#5", "1,5", longitud vacía). La fila 8 (marca G) es válida.
        self.assertEqual(filas_con_error, [2, 3, 4, 5, 6, 7])
        self.assertEqual(list(por_marca(r)), [("V-102", "G")])

    def test_4_marca_repetida(self):
        r = correr("4_conflicto")
        self.assertEqual(len(r["errores"]), 1)
        self.assertIn("repetida", r["errores"][0]["mensaje"])
        self.assertEqual(r["errores"][0]["fila"], 3)
        # La misma marca en OTRO elemento sí es válida
        self.assertIn(("V-102", "A"), por_marca(r))

    def test_5_diametro_fuera_de_tabla(self):
        r = correr("5_sin_solucion")
        self.assertEqual(len(r["pendientes"]), 1)
        self.assertIn("pendiente", r["pendientes"][0]["mensaje"])
        self.assertNotIn(("V-101", "X"), por_marca(r))
        self.assertEqual(fmt_kg(r["resumen"]["total_peso_mg"]), "34,14")

    def test_6_modificacion_traslapo_900(self):
        # Traslapo N.º 5 = 900: marca B = 14.000 + 900 = 14.900 mm
        # Peso = 14,9 m x 2 x 1,552 kg/m = 46,25 kg
        r = correr("6_modificacion_en_vivo")
        b = por_marca(r)[("V-101", "B")]
        self.assertEqual(b["longitud_total_mm"], 14900)
        self.assertEqual(fmt_kg(b["peso_mg"]), "46,25")


if __name__ == "__main__":
    unittest.main(verbosity=2)
