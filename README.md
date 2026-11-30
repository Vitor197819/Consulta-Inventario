# Inventario Tienda 6

Nueva versión construida para:

- `Vta2026(1).xlsx`
- `fallaApp(4).xlsx`

## Columnas reales detectadas

### Ventas
- CODIGO
- DESCRIPCION
- EXISTENCIA
- PZAS
- MONTO
- PRECIO

### Existencias
- CODIGO
- DESCRIPCION
- EXIST

## Reglas

- No se agregan ceros.
- No se eliminan ceros iniciales.
- El código se cruza tal como viene.
- Solo se limpia un posible `.0` de Excel.

## Cálculos

- Venta = MONTO
- Piezas vendidas = PZAS
- Existencia actual = EXIST
- % sobre venta total = venta de códigos consultados / venta total Vta2026

## Validación realizada con los archivos entregados

- Venta total: Q 5,298,950.79
- Códigos únicos en ventas: 11,216
- Códigos únicos en existencias: 51,364
- Códigos que cruzan directamente: 11,003


## Ubicaciones
Se agregó `XXVEProductAisleRack.csv` como tercer archivo de carga.
La app muestra todas las ubicaciones encontradas por artículo usando TIPO_UBICACION, ZONA, SUBZONA, ELEMENTO, VIGA y POSICION.


## Cantidad por ubicación

Se utiliza la columna `CANTIDAD` del archivo `XXVEProductAisleRack.csv`.

Cada ubicación muestra su cantidad correspondiente. Si un mismo código aparece
varias veces en exactamente la misma ubicación, las cantidades se suman antes
de mostrarse.


## Cruce robusto de códigos entre archivos
El código visible conserva su formato original, pero la clave interna de cruce elimina ceros iniciales en códigos numéricos. Por ejemplo, `0495089` y `495089` se consideran el mismo artículo.


## Tema visual EPA
- Amarillo principal: #FED403
- Azul principal: #003399
- Celeste de acento: #009FE3
- Campo de códigos con tipografía más grande y mayor contraste.


## Precio de venta destacado
- Se muestra antes del resumen de ventas.
- Para múltiples códigos se muestra un precio por código.

## Búsqueda por descripción
- En Consulta, elige Código o Descripción.
- Escribe al menos tres caracteres y pulsa Enter. Las palabras pueden aparecer en cualquier orden; no distingue mayúsculas ni acentos españoles.
- Selecciona uno o varios de los primeros 30 resultados y pulsa Consultar seleccionados.
- Usa la tabla products existente; no requiere archivos adicionales ni migraciones.

## Escáner de códigos externos
1. Actualiza en GitHub app.py, requirements.txt, Dockerfile y la carpeta scanner/ completa. Render debe reconstruir la imagen Docker.
2. En Administración, autentícate y carga codigos_externos_limpios.csv (o CSV con CODIAE,CODEAE). Pulsa Publicar códigos externos. Es independiente de las tres cargas diarias. La tabla codigos_externos se crea automáticamente con la conexión existente; requiere permiso CREATE/INSERT/DELETE. Cada publicación reemplaza el catálogo en una transacción. No modifica products.
3. En Consulta > Escanear, activa cámara y permite acceso en el navegador HTTPS. El lector en vivo usa html5-qrcode 2.3.8 desde unpkg; si el navegador, iframe o red bloquea esa función, usa la fotografía (decodificación local en servidor con zxing-cpp) o el campo manual. La cámara se detiene al leer un código.
4. Si hay varias equivalencias, elige el artículo. Si no hay equivalencia, puedes probar como código interno. UPC-A y EAN-13 con cero inicial se consultan conjuntamente. No se eliminan ceros de los códigos externos.
5. Prueba en iPhone y Android con códigos reales. No se ha probado contra Supabase ni cámaras físicas en este entorno.
