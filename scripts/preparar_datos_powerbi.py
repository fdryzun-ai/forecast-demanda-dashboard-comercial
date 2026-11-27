"""Arma las 4 tablas del modelo estrella para Power BI a partir del Excel original.

Uso:
    python scripts/preparar_datos_powerbi.py <excel_original.xlsx> <salida.xlsx>

Hojas de entrada usadas: 'Datos Sell-In', 'Productos', 'Clientes'.
Hojas de salida: Fact_SellIn, Dim_Productos, Dim_Clientes, Dim_Calendario.
"""
import sys

import pandas as pd

MESES_ES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio',
            'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']


def construir_fact(sellin: pd.DataFrame) -> pd.DataFrame:
    fact = sellin.copy()
    # La identificación sola no es única (varias sucursales por cliente): clave compuesta.
    fact['Cliente_Key'] = (fact['customer__identification'].astype('Int64').astype(str) + '-'
                           + fact['customer__branch_office'].astype('Int64').astype(str))
    fact = fact.rename(columns={
        'tipo': 'Tipo_Documento', 'number': 'Numero_Documento', 'date': 'Fecha',
        'seller': 'Vendedor', 'code': 'Codigo_Producto', 'description': 'Descripcion_Item',
        'quantity': 'Cantidad', 'price': 'Precio_Unitario', 'subtotal': 'Subtotal',
        'canal_venta': 'Canal_Venta',
    })
    cols = ['Fecha', 'Tipo_Documento', 'Numero_Documento', 'Vendedor', 'Cliente_Key',
            'Canal_Venta', 'Codigo_Producto', 'Descripcion_Item', 'Cantidad',
            'Precio_Unitario', 'Subtotal']
    return fact[cols]


def construir_productos(prod: pd.DataFrame, fact: pd.DataFrame) -> pd.DataFrame:
    dimp = prod.rename(columns={
        'code': 'Codigo_Producto', 'zzNombre_corto': 'Nombre_Corto', 'zz_Marca': 'Marca',
        'zz_subcategoria': 'Subcategoria', 'zz_Grupo': 'Grupo', 'ciclo_vida': 'Ciclo_Vida',
        'lead_time_dias': 'Lead_Time_Dias', 'active': 'Activo',
    })[['Codigo_Producto', 'Nombre_Corto', 'Marca', 'Subcategoria', 'Grupo',
        'Precio_Promedio', 'Ciclo_Vida', 'Lead_Time_Dias', 'Activo']]

    # Códigos del Sell-In sin maestro (envíos, kits, muestras, descuentos): se conservan como
    # "Sin categorizar" para que no desaparezcan de los gráficos al cruzar.
    faltantes = sorted(set(fact['Codigo_Producto']) - set(dimp['Codigo_Producto']), key=str)
    extra = []
    for codigo in faltantes:
        moda = fact.loc[fact['Codigo_Producto'] == codigo, 'Descripcion_Item'].mode()
        desc = str(moda.iloc[0]) if len(moda) else str(codigo)
        extra.append({'Codigo_Producto': codigo, 'Nombre_Corto': desc[:40], 'Marca': 'Sin categorizar',
                      'Subcategoria': 'Otros (envío/kits/descuentos)', 'Grupo': 'Sin categorizar',
                      'Precio_Promedio': None, 'Ciclo_Vida': 'N/A', 'Lead_Time_Dias': None,
                      'Activo': True})
    return pd.concat([dimp, pd.DataFrame(extra)], ignore_index=True)


def construir_clientes(cli: pd.DataFrame) -> pd.DataFrame:
    dimc = cli.copy()
    dimc['Cliente_Key'] = (dimc['identification'].astype('Int64').astype(str) + '-'
                           + dimc['branch_office'].astype('Int64').astype(str))
    dimc = dimc.rename(columns={
        'identification': 'Identificacion', 'branch_office': 'Sucursal',
        'commercial_name': 'Nombre_Comercial', 'Name Value': 'Nombre',
        'address__city__country_name': 'Pais', 'address__city__state_name': 'Departamento',
        'address__city__city_name': 'Ciudad', 'Es Bella Piel': 'Es_Bella_Piel',
        'Mediana Dias Entre Compras': 'Mediana_Dias_Entre_Compras', 'active': 'Activo',
    })
    return dimc[['Cliente_Key', 'Identificacion', 'Sucursal', 'Nombre_Comercial', 'Nombre', 'Pais',
                 'Departamento', 'Ciudad', 'Es_Bella_Piel', 'Mediana_Dias_Entre_Compras', 'Activo']]


def construir_calendario(fact: pd.DataFrame) -> pd.DataFrame:
    inicio = fact['Fecha'].min().replace(day=1)
    cal = pd.DataFrame({'Fecha': pd.date_range(inicio, fact['Fecha'].max(), freq='D')})
    cal['Año'] = cal['Fecha'].dt.year
    cal['Mes_Num'] = cal['Fecha'].dt.month
    cal['Mes'] = cal['Mes_Num'].apply(lambda m: MESES_ES[m - 1])
    cal['MesAño'] = cal['Mes'].str[:3] + '-' + cal['Año'].astype(str)
    cal['MesAño_Orden'] = cal['Año'] * 100 + cal['Mes_Num']  # para ordenar MesAño cronológicamente
    cal['Trimestre'] = 'Q' + cal['Fecha'].dt.quarter.astype(str)
    return cal


def main(origen: str, destino: str) -> None:
    sellin = pd.read_excel(origen, sheet_name='Datos Sell-In')
    prod = pd.read_excel(origen, sheet_name='Productos')
    cli = pd.read_excel(origen, sheet_name='Clientes')

    fact = construir_fact(sellin)
    tablas = {
        'Fact_SellIn': fact,
        'Dim_Productos': construir_productos(prod, fact),
        'Dim_Clientes': construir_clientes(cli),
        'Dim_Calendario': construir_calendario(fact),
    }
    with pd.ExcelWriter(destino, engine='openpyxl') as writer:
        for nombre, df in tablas.items():
            df.to_excel(writer, sheet_name=nombre, index=False)
            print(f'{nombre}: {df.shape[0]:,} filas')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
