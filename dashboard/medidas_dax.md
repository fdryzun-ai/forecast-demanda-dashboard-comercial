# Medidas y columnas calculadas (DAX)

## Medidas (tabla `Fact_SellIn`)

```dax
Facturación Neta = SUM ( Fact_SellIn[Subtotal] )

Unidades Netas = SUM ( Fact_SellIn[Cantidad] )

Facturación Bruta =
CALCULATE ( [Facturación Neta], Fact_SellIn[Tipo_Documento] = "Invoice" )

Devoluciones ($) =
CALCULATE ( [Facturación Neta], Fact_SellIn[Tipo_Documento] = "Credit_note" ) * -1

% Devoluciones =
DIVIDE ( [Devoluciones ($)], [Facturación Bruta] )

Facturación Neta (Mes Anterior) =
CALCULATE ( [Facturación Neta], DATEADD ( Dim_Calendario[Fecha], -1, MONTH ) )

% Crec. Facturación (MoM) =
DIVIDE ( [Facturación Neta] - [Facturación Neta (Mes Anterior)], [Facturación Neta (Mes Anterior)] )

Unidades Netas (Mes Anterior) =
CALCULATE ( [Unidades Netas], DATEADD ( Dim_Calendario[Fecha], -1, MONTH ) )

% Crec. Unidades (MoM) =
DIVIDE ( [Unidades Netas] - [Unidades Netas (Mes Anterior)], [Unidades Netas (Mes Anterior)] )
```

Como las notas de crédito ya vienen en negativo, `Facturación Neta` es la suma directa de `Subtotal`. `Devoluciones ($)` se multiplica por -1 para mostrarse en positivo.

## Columnas calculadas (tabla `Dim_Clientes`)

Son columnas y no medidas porque necesitan un valor fijo por cliente, independiente de los filtros del reporte.

```dax
Última Compra =
CALCULATE (
    MAX ( Fact_SellIn[Fecha] ),
    Fact_SellIn[Tipo_Documento] = "Invoice"
)

Días Desde Última Compra =
DATEDIFF ( Dim_Clientes[Última Compra], TODAY (), DAY )

Estado de Recompra =
VAR Umbral = Dim_Clientes[Mediana_Dias_Entre_Compras] * 1.5
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( Dim_Clientes[Última Compra] ), "Sin compras",
        ISBLANK ( Dim_Clientes[Mediana_Dias_Entre_Compras] ), "Historial insuficiente",
        Dim_Clientes[Días Desde Última Compra] > Umbral, "En riesgo",
        "Activo"
    )

Cliente_Display =
VAR NC = TRIM ( Dim_Clientes[Nombre_Comercial] )
VAR N = TRIM ( Dim_Clientes[Nombre] )
RETURN
    SWITCH (
        TRUE (),
        NOT ISBLANK ( NC ) && NC <> "", NC,
        NOT ISBLANK ( N ) && N <> "", N,
        "Sin nombre registrado"
    )
```

`Estado de Recompra` usa `SWITCH ( TRUE (), … )` porque el `IF` de DAX solo acepta tres argumentos. El criterio de riesgo es **1,5 × la mediana propia de cada cliente**, no un umbral único para todos. Como depende de `TODAY()`, la cantidad de clientes en riesgo cambia de un día para otro.
