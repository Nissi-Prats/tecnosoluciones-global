# TecnoSoluciones Global

Versión de práctica basada en el avance de Nissi y Eli. Conserva Flask, Docker, el puerto 5000, la comprobación de salud y la ruta de pedidos. La aplicación registra usuarios, consulta inventario por sucursal, guarda pedidos con folio, administra productos y descarga ventas y existencias para Power BI. Las fichas PNG del catálogo y sus datos son material académico ficticio. Los importes se almacenan en centavos y se muestran en pesos mexicanos.

## Reproducción

En una cuenta autorizada de AWS y en Ohio, usa una llave de Linux llamada tec-enrique. Desde CloudShell ejecuta `bash scripts/crear-aws.sh`. La plantilla CloudFormation crea los recursos de esta versión. El despliegue de la aplicación se hace mediante el túnel SSH y el comando `tec-instalar` que se instala en el servidor. El instalador imprime la dirección del navegador y cómo consultar de forma privada la contraseña de administración. El servidor EC2 usa Amazon Linux 2023. La base es MySQL 8.4 en RDS privado. S3 conserva las imágenes y Lambda calcula el importe de la partida. La compra, su detalle y el ajuste de inventario se confirman juntos en MySQL. El cálculo de la función devuelve centavos.

La configuración de la EC2, los permisos y la aplicación pertenecen a la cuenta donde se ejecute CloudFormation. Las evidencias del balanceador, la CDN y el flujo de despliegue del prototipo anterior se conservan como antecedentes. La versión actual registra la construcción y las pruebas en GitHub Actions y el despliegue reproducible desde CloudShell y EC2. La pila genera costos o consume créditos mientras esté activa. Al finalizar la demostración y guardar sus resultados, el titular puede retirar exclusivamente esta pila con `bash scripts/retirar-aws.sh`. La eliminación borra el contenido de su RDS y bucket. Las instantáneas manuales siguen la política de quien las creó.

## Demostración local

Se puede iniciar una sesión local con Python 3.10 o posterior. En un entorno virtual instala Flask (`python -m pip install "Flask>=3.1.2,<4"`) y ejecuta `python app/gestionar.py local`. El programa pide una contraseña de administración la primera vez y sirve en 127.0.0.1:8080. Usa SQLite y una invocación local de la misma función de cálculo. Este recorrido se identifica como práctica local.

## Evidencia y acceso

El administrador de la aplicación usa admin@tecno.example. Los clientes registran sus propias cuentas ficticias. La vista Tablero permite obtener ventas.csv e inventario.csv a partir de los pedidos confirmados. El inventario inicial del teclado USB es 10 en Centro y 4 en Norte. Cada unidad cuesta $300. Repetir el instalador conserva los pedidos y las existencias. Las contraseñas, las llaves y las capturas de cuentas personales se mantienen fuera de Git.

En un entorno virtual con las dependencias instaladas ejecuta `python -m unittest discover -s tests -v` para comprobar la compra y las vistas sobre una base temporal.

El flujo de la rama de entrega también despliega la imagen en el entorno temporal del ejecutor de GitHub y comprueba `/health` y `/login`. En AWS, desde la sesión SSH, `sudo docker exec -w /tienda/app tec-web python comprobar.py` consulta el folio y el inventario guardados en MySQL. `bash ~/tec-tienda/scripts/prueba-local.sh` mide una petición de referencia y cinco pares de peticiones al propio servidor.
