# RevisionDual — Transformación de Cortantes Locales a Globales y Revisión de Sistema Dual (ETABS)

Herramienta en Python para transformar fuerzas cortantes locales (`V2`, `V3`) de elementos **Pier** exportados desde ETABS hacia coordenadas globales (`Vx_global`, `Vy_global`) mediante el ángulo `AxisAngle`, exportar los resultados consolidados a Excel y generar perfiles verticales de cortante por nivel con el desglose de cortantes basales y porcentajes de participación entre **Muros** y **Columnas** (verificación de sistema dual).

## Estructura del proyecto (`RevisionDual`)

```text
RevisionDual/
├── ComparacionParticipacionDual.py  # Script principal de transformación y graficación
├── Input_ETABS.xlsx                 # Archivo de entrada exportado desde ETABS
├── Pier_Forces_Global.xlsx          # Archivo de salida con fuerzas transformadas a ejes globales
├── grafica_1_SX_Vx_basal.png        # Perfil de cortante Vx global y cortante basal (caso SX)
├── grafica_2_SY_Vy_basal.png        # Perfil de cortante Vy global y cortante basal (caso SY)
└── README.md                        # Documentación del proyecto
```

## Requisitos e instalación

1. Tener **Python 3.9+** instalado.
2. Instalar las dependencias necesarias:

```bash
pip install numpy pandas matplotlib openpyxl
```

## Formato de entrada esperado (`Input_ETABS.xlsx`)

El libro de Excel debe contener las siguientes dos hojas con el formato estándar de exportación de tablas de ETABS (fila 2 con encabezados y fila 3 con unidades):

1. **`Pier Section Properties`**:
   * `Story`: nivel del edificio.
   * `Pier`: identificador del elemento o grupo (`Muros`, `Columnas`).
   * `AxisAngle`: ángulo de rotación (en grados) del eje local 2 respecto al eje global $+X$.

2. **`Pier Forces`**:
   * `Story`: nivel del edificio.
   * `Pier`: identificador del elemento o grupo (`Muros`, `Columnas`).
   * `Output Case`: caso de carga sísmica (`002_+-SX`, `003_+-SY`).
   * `V2`, `V3`: fuerzas cortantes en ejes locales (en $\text{tonf}$).

## Formulación de transformación

A partir del ángulo $\theta = \text{AxisAngle}$ (en radianes) de cada *Pier* y nivel:

$$V_{x,\text{global}} = \left| V_2 \cos(\theta) - V_3 \sin(\theta) \right|$$

$$V_{y,\text{global}} = \left| V_2 \sin(\theta) + V_3 \cos(\theta) \right|$$

*(Se emplea el valor absoluto para mantener la congruencia de magnitudes en envolventes modales/espectrales `Max` antes de sumar los subsistemas de muros y columnas).*

## Ejecución

Dentro de la carpeta `RevisionDual`, ejecuta:

```bash
python ComparacionParticipacionDual.py
```

El script generará automáticamente:
* **`Pier_Forces_Global.xlsx`**: tabla completa con `AxisAngle`, `Vx_global` y `Vy_global` por nivel, *pier* y caso de carga.
* **`grafica_1_SX_Vx_basal.png`**: distribución en altura de $V_x$ global (`002_+-SX`) para Muros, Columnas y la Suma total, destacando el cortante basal en el nivel inferior y los porcentajes `Muros/Suma` y `Columnas/Suma`.
* **`grafica_2_SY_Vy_basal.png`**: distribución en altura de $V_y$ global (`003_+-SY`) con el mismo desglose basal y porcentual.

## Subir cambios a GitHub

```bash
cd RevisionDual
git init
git add ComparacionParticipacionDual.py README.md
git commit -m "Agrega documentación y script ComparacionParticipacionDual.py"
git branch -M main
git remote add origin https://github.com/<TU_USUARIO>/RevisionDual.git
git push -u origin main
```