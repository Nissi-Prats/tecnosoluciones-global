CREATE TABLE IF NOT EXISTS usuarios (
    id VARCHAR(32) PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    correo VARCHAR(160) NOT NULL UNIQUE,
    clave_hash VARCHAR(220) NOT NULL,
    rol VARCHAR(12) NOT NULL
);
CREATE TABLE IF NOT EXISTS sucursales (
    id VARCHAR(8) PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS productos (
    sku VARCHAR(24) PRIMARY KEY,
    nombre VARCHAR(90) NOT NULL,
    precio_centavos INTEGER NOT NULL CHECK (precio_centavos > 0),
    imagen VARCHAR(120) NOT NULL
);
CREATE TABLE IF NOT EXISTS inventario (
    sucursal_id VARCHAR(8) NOT NULL,
    sku VARCHAR(24) NOT NULL,
    existencias INTEGER NOT NULL CHECK (existencias >= 0),
    PRIMARY KEY (sucursal_id, sku),
    FOREIGN KEY (sucursal_id) REFERENCES sucursales(id),
    FOREIGN KEY (sku) REFERENCES productos(sku)
);
CREATE TABLE IF NOT EXISTS pedidos (
    folio VARCHAR(32) PRIMARY KEY,
    usuario_id VARCHAR(32) NOT NULL,
    sucursal_id VARCHAR(8) NOT NULL,
    fecha_utc VARCHAR(19) NOT NULL,
    total_centavos INTEGER NOT NULL CHECK (total_centavos > 0),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (sucursal_id) REFERENCES sucursales(id)
);
CREATE TABLE IF NOT EXISTS detalle_pedido (
    folio VARCHAR(32) NOT NULL,
    sku VARCHAR(24) NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    precio_centavos INTEGER NOT NULL CHECK (precio_centavos > 0),
    PRIMARY KEY (folio, sku),
    FOREIGN KEY (folio) REFERENCES pedidos(folio),
    FOREIGN KEY (sku) REFERENCES productos(sku)
);
