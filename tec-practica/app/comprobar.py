"""Muestra el folio de la demostración y el inventario directamente desde la base."""
from decimal import Decimal

import negocio


def comprobar():
    print("Base consultada:", "RDS MySQL" if negocio.ES_MYSQL else "SQLite local")
    compra_sql = """SELECT p.folio, s.nombre AS sucursal, pr.nombre AS producto,
                           d.cantidad, p.total_centavos
                    FROM pedidos p JOIN detalle_pedido d ON d.folio = p.folio
                    JOIN sucursales s ON p.sucursal_id = s.id
                    JOIN productos pr ON pr.sku = d.sku
                    ORDER BY p.fecha_utc DESC, p.folio LIMIT 5"""
    for venta in negocio.consultar(compra_sql):
        pesos = Decimal(venta['total_centavos']) / 100
        print(f"Folio {venta['folio']} | {venta['sucursal']} | {venta['producto']} | "
              f"{venta['cantidad']} unidades | ${pesos:.2f} MXN")
    stock_sql = """SELECT s.nombre AS sucursal, i.existencias
                   FROM inventario i JOIN sucursales s ON s.id = i.sucursal_id
                   WHERE i.sku = ? ORDER BY s.nombre"""
    for fila in negocio.consultar(stock_sql, ("TEC-001",)):
        print(f"Teclado USB | {fila['sucursal']} | {fila['existencias']} unidades")


if __name__ == '__main__':
    comprobar()
