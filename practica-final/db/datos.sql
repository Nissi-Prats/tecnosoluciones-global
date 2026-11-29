INSERT IGNORE INTO sucursales (id, nombre) VALUES
    ('CEN', 'Centro'),
    ('NOR', 'Norte'),
    ('SUR', 'Sur'),
    ('ORI', 'Oriente'),
    ('PON', 'Poniente');

INSERT IGNORE INTO productos (sku, nombre, precio_centavos, imagen) VALUES
    ('TEC-001', 'Teclado USB', 30000, 'teclado.png'),
    ('TEC-002', 'Mouse óptico', 15000, 'mouse.png'),
    ('TEC-003', 'Audífonos', 45000, 'audifonos.png');

INSERT IGNORE INTO inventario (sucursal_id, sku, existencias) VALUES
    ('CEN', 'TEC-001', 10), ('NOR', 'TEC-001', 4), ('SUR', 'TEC-001', 6),
    ('ORI', 'TEC-001', 5), ('PON', 'TEC-001', 3),
    ('CEN', 'TEC-002', 12), ('NOR', 'TEC-002', 7), ('SUR', 'TEC-002', 8),
    ('ORI', 'TEC-002', 4), ('PON', 'TEC-002', 6),
    ('CEN', 'TEC-003', 6), ('NOR', 'TEC-003', 3), ('SUR', 'TEC-003', 5),
    ('ORI', 'TEC-003', 2), ('PON', 'TEC-003', 4);
