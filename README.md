Se ejecutó una prueba de carga con Locust utilizando 50 usuarios concurrentes y una tasa de ingreso de 5 usuarios por segundo. El 30% de las acciones simuló compras mediante POST /orders, mientras que el 70% restante simuló navegación del catálogo mediante GET /products.

Durante la prueba se observó que el endpoint /health mantuvo tiempos de respuesta bajos, ya que no depende de la base de datos. En cambio, /products aumentó su latencia cuando existían muchos pedidos en curso. Esto evidencia el acoplamiento del sistema monolítico a través de la base de datos compartida.

Además, en escenarios de mayor concurrencia puede aparecer el error QueuePool limit exceeded, lo que demuestra que el pool de conexiones de la base de datos se convierte en un cuello de botella del sistema.