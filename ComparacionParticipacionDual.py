import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 1. Lectura y limpieza de datos desde el Excel exportado de ETABS
# ---------------------------------------------------------------------------
input_path = "Input_ETABS.xlsx"
output_excel = "Pier_Forces_Global.xlsx"

xls = pd.ExcelFile(input_path)
if "Pier Section Properties" not in xls.sheet_names or "Pier Forces" not in xls.sheet_names:
    raise ValueError(f"Faltan hojas requeridas. Hojas disponibles: {xls.sheet_names}")

psp = pd.read_excel(input_path, sheet_name="Pier Section Properties", header=1).iloc[1:].copy()
pf = pd.read_excel(input_path, sheet_name="Pier Forces", header=1).iloc[1:].copy()

psp.columns = psp.columns.astype(str).str.strip()
pf.columns = pf.columns.astype(str).str.strip()

for df in (psp, pf):
    for col in ("Story", "Pier", "Output Case"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

psp["AxisAngle"] = pd.to_numeric(psp["AxisAngle"], errors="coerce")
for col in ("P", "V2", "V3", "T", "M2", "M3"):
    if col in pf.columns:
        pf[col] = pd.to_numeric(pf[col], errors="coerce")

# ---------------------------------------------------------------------------
# 2. Asociación de AxisAngle y transformación de V2, V3 a ejes globales (X, Y)
# ---------------------------------------------------------------------------
angles_story_pier = (
    psp[["Story", "Pier", "AxisAngle"]]
    .dropna(subset=["AxisAngle"])
    .drop_duplicates(subset=["Story", "Pier"])
)

df_out = pf.merge(angles_story_pier, on=["Story", "Pier"], how="left")

if df_out["AxisAngle"].isna().any():
    fallback_angle = psp.dropna(subset=["AxisAngle"]).groupby("Pier")["AxisAngle"].first()
    df_out["AxisAngle"] = df_out["AxisAngle"].fillna(df_out["Pier"].map(fallback_angle))

if df_out["AxisAngle"].isna().any():
    missing = df_out[df_out["AxisAngle"].isna()][["Story", "Pier"]].drop_duplicates()
    raise ValueError(f"No se encontró AxisAngle para las combinaciones Story/Pier:\n{missing}")

theta_rad = np.radians(df_out["AxisAngle"])
cos_t = np.cos(theta_rad)
sin_t = np.sin(theta_rad)

# Magnitud proyectada a coordenadas globales para envolventes modales/espectrales (Max)
df_out["Vx_global"] = np.abs(df_out["V2"] * cos_t - df_out["V3"] * sin_t)
df_out["Vy_global"] = np.abs(df_out["V2"] * sin_t + df_out["V3"] * cos_t)

df_out.to_excel(output_excel, index=False)
print(f"Archivo exportado: {output_excel} ({len(df_out)} filas)")

# ---------------------------------------------------------------------------
# 3. Función auxiliar para graficar por caso y componente principal
# ---------------------------------------------------------------------------
# Orden de niveles de abajo hacia arriba (base en índice 0)
story_order = list(dict.fromkeys(psp["Story"]))[::-1]
base_story = story_order[0]
y = np.arange(len(story_order))


def plot_shear_profile(df_data, output_case, value_col, xlabel, title, filename):
    sub = df_data[df_data["Output Case"] == output_case]
    piv = (
        sub.pivot(index="Story", columns="Pier", values=value_col)
        .reindex(story_order)
        .fillna(0.0)
    )
    piv["Muros"] = piv.get("Muros", 0.0)
    piv["Columnas"] = piv.get("Columnas", 0.0)
    piv["Suma"] = piv["Muros"] + piv["Columnas"]

    v_m = piv.loc[base_story, "Muros"]
    v_c = piv.loc[base_story, "Columnas"]
    v_s = piv.loc[base_story, "Suma"]

    pct_m = (v_m / v_s * 100.0) if v_s != 0 else 0.0
    pct_c = (v_c / v_s * 100.0) if v_s != 0 else 0.0

    fig, ax = plt.subplots(figsize=(9, 8))
    ax.plot(piv["Muros"], y, marker="o", linewidth=2, color="#1f4e78", label="Muros")
    ax.plot(piv["Columnas"], y, marker="s", linewidth=2, color="#c55a11", label="Columnas")
    ax.plot(
        piv["Suma"],
        y,
        marker="^",
        linewidth=2.5,
        linestyle="--",
        color="#2e75b6",
        label="Suma (Muros + Columnas)",
    )

    ax.scatter(
        [v_c, v_m, v_s],
        [0, 0, 0],
        s=80,
        zorder=5,
        color=["#c55a11", "#1f4e78", "#2e75b6"],
        edgecolors="black",
        linewidth=0.8,
    )

    ax.annotate(
        f"{v_c:,.2f} t\n({pct_c:.1f}%)",
        xy=(v_c, 0),
        xytext=(v_c + 60, 0.35),
        fontsize=8.5,
        fontweight="bold",
        color="#c55a11",
        arrowprops=dict(arrowstyle="->", color="#c55a11", lw=1),
    )
    ax.annotate(
        f"{v_m:,.2f} t\n({pct_m:.1f}%)",
        xy=(v_m, 0),
        xytext=(v_m - 560, 0.55),
        fontsize=8.5,
        fontweight="bold",
        color="#1f4e78",
        arrowprops=dict(arrowstyle="->", color="#1f4e78", lw=1),
    )
    ax.annotate(
        f"{v_s:,.2f} t\n(100%)",
        xy=(v_s, 0),
        xytext=(v_s - 240, -0.85),
        fontsize=8.5,
        fontweight="bold",
        color="#2e75b6",
        arrowprops=dict(arrowstyle="->", color="#2e75b6", lw=1),
    )

    summary_box = (
        f"Cortante Basal (Nivel {base_story})\n"
        "─────────────────────────────\n"
        f"• Muros:     {v_m:8,.2f} tonf ({pct_m:5.2f}%)\n"
        f"• Columnas:  {v_c:8,.2f} tonf ({pct_c:5.2f}%)\n"
        f"• Suma:      {v_s:8,.2f} tonf (100.00%)"
    )
    ax.text(
        0.98,
        0.56,
        summary_box,
        transform=ax.transAxes,
        fontsize=9,
        family="monospace",
        verticalalignment="top",
        horizontalalignment="right",
        bbox=dict(
            boxstyle="round,pad=0.5",
            facecolor="#f4f7fa",
            edgecolor="#1f4e78",
            alpha=0.95,
        ),
    )

    ax.axvline(0, color="gray", linewidth=0.9, linestyle=":")
    ax.set_yticks(y)
    ax.set_yticklabels(story_order)
    ax.set_ylim(-1.3, len(story_order) - 0.3)
    ax.set_xlim(-120, 2750)
    ax.set_ylabel("Nivel (Story)", fontsize=11)
    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_title(title, fontsize=12.5, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend(loc="upper right", frameon=True)
    plt.tight_layout()
    plt.savefig(filename, dpi=220)
    plt.close()

    print(
        f"[{output_case} | {value_col}] Basal ({base_story}): "
        f"Muros={v_m:,.2f} tonf ({pct_m:.2f}%), "
        f"Columnas={v_c:,.2f} tonf ({pct_c:.2f}%), "
        f"Suma={v_s:,.2f} tonf"
    )


# ---------------------------------------------------------------------------
# 4. Generación de gráficas: SX -> Vx global | SY -> Vy global
# ---------------------------------------------------------------------------
plot_shear_profile(
    df_out,
    output_case="002_+-SX",
    value_col="Vx_global",
    xlabel="Vx Global (tonf)",
    title="Caso 002_+-SX: Cortante Vx Global por Nivel y Cortante Basal",
    filename="grafica_1_SX_Vx_basal.png",
)

plot_shear_profile(
    df_out,
    output_case="003_+-SY",
    value_col="Vy_global",
    xlabel="Vy Global (tonf)",
    title="Caso 003_+-SY: Cortante Vy Global por Nivel y Cortante Basal",
    filename="grafica_2_SY_Vy_basal.png",
)