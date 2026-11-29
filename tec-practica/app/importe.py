"""Operación utilizada por AWS Lambda y por la práctica local."""
def handler(event, context):
    cantidad = event.get("cantidad")
    precio = event.get("precio_centavos")
    if type(cantidad) is not int or not 1 <= cantidad <= 1000:
        raise ValueError("La cantidad debe ser un entero entre 1 y 1000.")
    if type(precio) is not int or not 1 <= precio <= 2_000_000:
        raise ValueError("Precio unitario fuera del rango permitido.")
    return {"total_centavos": precio * cantidad}
