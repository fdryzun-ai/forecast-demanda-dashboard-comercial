# Pronóstico de demanda y dashboard comercial

Caso técnico sobre datos de una empresa de dermocosmética que vende por dos canales: **venta directa al público** ("Resto") y un **minorista** ("Bella Piel"). El trabajo tiene dos partes:

1. **Modelo predictivo**: pronóstico de unidades por producto, canal y mes.
2. **Dashboard comercial en Power BI**: vista pensada para un gerente comercial.

> **English summary:** demand-forecasting model (global LightGBM, 36 product×channel series, temporal validation against naive baselines) plus a Power BI sales dashboard built on a star schema (net sales, growth vs. previous month, returns %, top products/customers, geography, and a repurchase-cycle churn-risk flag). The source data is confidential and is **not** included in this repository.

---

## 1. Modelo predictivo

📓 [`notebooks/modelo_predictivo.ipynb`](notebooks/modelo_predictivo.ipynb)

**Problema:** predecir `unidades` por producto (`zzNombre_corto`), canal y mes. Son 36 series con solo 19 meses de historia (ene-2025 a jul-2026), y varios productos son nuevos.

**Enfoque**

- **Baselines primero:** (a) lo vendido el mes anterior y (b) el promedio de los últimos 3 meses. El modelo tiene que ganarles para justificar su complejidad.
- **Validación temporal, no aleatoria:** entrena hasta abril de 2026 y evalúa en mayo, junio y julio de 2026.
- **Un único modelo global (LightGBM)** entrenado con todas las series juntas, para que los productos con poca historia aprovechen lo aprendido del resto.
- **Features:** lags (1, 2, 3 y 12 meses), medias móviles de 3 y 6 meses, mes del año, antigüedad de la serie, atributos del producto (marca, subcategoría, precio promedio, lead time) y, para Bella Piel, stock y sell-out **rezagados un mes**.
- **Control de leakage:** `stock_final = stock_inicial + unidades − unidades_sellout`. Usar el stock o el sell-out del mes en curso le "regalaría" la respuesta al modelo, por eso solo entran con rezago.
- **Negativos:** se mantienen sin truncar; representan devoluciones netas reales (9 de 560 filas).

**Resultados (set de test: may–jul 2026)**

| Modelo | MAE | MAPE (%) | WAPE (%) |
|---|---|---|---|
| Baseline: mes anterior | 114.9 | 70.4 | 34.6 |
| Baseline: promedio 3 meses | 104.8 | 98.1 | 31.5 |
| **LightGBM (global)** | **102.4** | 112.6 | **30.8** |

Lectura honesta: el modelo mejora a los baselines en **MAE y WAPE**, pero el margen es moderado, algo esperable con ~19 meses de historia. El **MAPE** empeora porque unos pocos meses con ventas muy bajas distorsionan el porcentaje, por eso se prioriza WAPE. En una comparación aparte, XGBoost dio resultados prácticamente iguales, así que se mantuvo LightGBM.

**Límites y próximos pasos:** el horizonte es de 1 mes; en producción, por el lead time de fabricación, habría que pronosticar varios meses de forma recursiva. Más historia y/o granularidad diaria o semanal (hojas Sell-In / Sell-Out) es el camino natural para mejorar.

---

## 2. Dashboard comercial (Power BI)

Preguntas que responde: *¿cuánto vendimos?, ¿crecemos o caemos?, ¿qué productos y clientes tiran?, ¿de dónde viene la plata?*

| Página | Contenido |
|---|---|
| **Resumen Ejecutivo** | Facturación neta y unidades con % de crecimiento vs. mes anterior, % de devoluciones, evolución mensual, top productos, top clientes, filtros de fecha y canal |
| **Categorías y Geografía** | Ventas por marca y subcategoría, mapa por ciudad |
| **Clientes en Riesgo** | Clientes que superaron 1,5× su propia mediana de días entre compras |

**Decisiones de modelado**

- Todas las cifras son **netas**: las notas de crédito vienen en negativo y se suman a las facturas.
- **Esquema estrella:** `Fact_SellIn` + `Dim_Productos`, `Dim_Clientes` y `Dim_Calendario`.
- **Clave compuesta de cliente** (`identificación-sucursal`): la identificación sola no es única porque un cliente puede tener varias sucursales.
- 33 códigos de producto del Sell-In (envíos, kits, muestras, descuentos; ~1,2 % de la facturación) no existen en el maestro de productos. Se agregaron como "Sin categorizar" para que no desaparezcan de los gráficos.
- **Riesgo de fuga:** se separa "Historial insuficiente" (clientes sin mediana calculable) de "En riesgo", en vez de forzarlos a una categoría que no les corresponde. El indicador usa `TODAY()`, así que se recalcula cada vez que se abre el reporte.

Detalle técnico:

- [`dashboard/modelo_de_datos.md`](dashboard/modelo_de_datos.md): tablas, relaciones y limpieza.
- [`dashboard/medidas_dax.md`](dashboard/medidas_dax.md): todas las medidas y columnas calculadas.
- [`scripts/preparar_datos_powerbi.py`](scripts/preparar_datos_powerbi.py): arma las 4 tablas del modelo a partir del Excel original.

---

## Cómo reproducirlo

```bash
pip install -r requirements.txt
# Colocar el Excel original (no incluido) en la raíz con el nombre Test_entrevista__2_.xlsx
jupyter notebook notebooks/modelo_predictivo.ipynb
python scripts/preparar_datos_powerbi.py Test_entrevista__2_.xlsx PowerBI_Modelo_Datos.xlsx
```

## Sobre los datos

Los datos pertenecen a una empresa real y son confidenciales, por eso **no se incluyen** ni el Excel original ni el archivo `.pbix` (que lleva los datos embebidos). Las salidas del notebook se muestran a nivel producto/mes.
