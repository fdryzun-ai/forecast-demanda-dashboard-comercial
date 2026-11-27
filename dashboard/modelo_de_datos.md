# Modelo de datos (esquema estrella)

| Tabla | Rol | Filas | Clave |
|---|---|---|---|
| `Fact_SellIn` | Hechos: facturas y notas de crédito | 52.111 | `Codigo_Producto`, `Cliente_Key`, `Fecha` |
| `Dim_Productos` | Marca, subcategoría, grupo, precio promedio, lead time | 122 (89 + 33 sin categorizar) | `Codigo_Producto` |
| `Dim_Clientes` | Ciudad, tipo de cliente, mediana de días entre compras | 2.862 | `Cliente_Key` |
| `Dim_Calendario` | Fechas continuas, marcada como tabla de fechas | 1.256 días (2023-03-01 a 2026-08-07) | `Fecha` |

## Relaciones (todas 1 → * hacia `Fact_SellIn`, filtro en una dirección)

- `Dim_Productos[Codigo_Producto]` → `Fact_SellIn[Codigo_Producto]`
- `Dim_Clientes[Cliente_Key]` → `Fact_SellIn[Cliente_Key]`
- `Dim_Calendario[Fecha]` → `Fact_SellIn[Fecha]`

`Dim_Calendario[MesAño]` se ordena por `MesAño_Orden` para que el eje temporal salga cronológico.

## Decisiones de limpieza

**Facturas y notas de crédito.** `tipo` toma los valores `Invoice` y `Credit_note`. Las notas de crédito (1.340 filas, 2,6 %) ya vienen con cantidad y subtotal negativos, así que la venta neta es una suma directa, sin restas manuales.

**Clave de cliente.** En la hoja de clientes, `identification` tiene 2.709 valores únicos para 2.862 filas, porque un mismo cliente puede tener varias sucursales. Se construyó `Cliente_Key = identification + "-" + branch_office`, que sí es única, y todos los clientes del Sell-In encuentran su correspondencia.

**Códigos de producto sin maestro.** 33 de los 117 códigos del Sell-In no existen en la tabla de productos: envíos, kits, muestras gratis y descuentos. Afectan 1.715 filas, cerca del 1,2 % de la facturación. Se agregaron a `Dim_Productos` como "Sin categorizar" en vez de perderlos en el cruce.

**Nombre de cliente.** Muchos clientes no tienen `Nombre_Comercial`; sin tratamiento, todos caían en un único "(En blanco)" que aparecía como el mayor cliente. `Cliente_Display` usa nombre comercial, luego nombre, y si no hay ninguno, "Sin nombre registrado".

**Ciclo de recompra.** 1.837 de los 2.862 clientes no tienen mediana de días entre compras (historial insuficiente). Se muestran aparte y no se los clasifica como "en riesgo" ni "activos".
