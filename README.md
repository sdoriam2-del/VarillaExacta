# VarillaExacta — Cartilla de acero con traslapos

Proyecto del Grupo 2 para convertir una tarea de obra en una herramienta de cálculo. Recibe tablas CSV, valida barras y diámetros, calcula longitudes, tramos, peso y pedido por diámetro.

## Usar el programa

En Windows, abra `VarillaExacta.exe` con doble clic. Para comenzar, use los archivos de `datos_ejemplo/` o siga `MANUAL_DE_OPERACION.txt`. El ejecutable se entrega junto a sus datos de ejemplo en el ZIP portable. Este repositorio contiene el código fuente y las pruebas.

## Código y pruebas

- `app.py`: interfaz gráfica.
- `logica_acero.py`: lectura, validación, cálculos y exportación.
- `pruebas.py` y `pruebas/`: casos normal, límite, inválido, conflicto, sin solución y modificación en vivo.
- `EVIDENCIA_PRUEBAS.txt`: resultado observado al ejecutar `python pruebas.py` el 10/12/2026.

Para repetir las pruebas desde una consola en esta carpeta:

```powershell
python pruebas.py
```

Para reconstruir el ejecutable en Windows con Python instalado, haga doble clic en `construir_exe.bat`.

## Datos y operación

`datos_ejemplo/` contiene el caso de la viga V-101. Los formatos de CSV, pasos de uso, mensajes de error y límites están en `MANUAL_DE_OPERACION.txt`.

## Decisiones, alcance y uso de IA

`COMENTARIOS.txt` documenta las decisiones de cálculo, el caso resuelto a mano, los escenarios de prueba y el registro del uso de IA. La aplicación no usa IA mientras se ejecuta. El programa usa ganchos y traslapos indicados en la tabla; no genera plan de corte ni verifica cuantías.

## Archivos de compilación

`build/`, `dist/` y `VarillaExacta.spec` se omiten del paquete de entrega. El ejecutable compilado está en la raíz y `construir_exe.bat` permite regenerarlo.

