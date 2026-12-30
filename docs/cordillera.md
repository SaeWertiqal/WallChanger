# Cordillera: diseño del pop-up

**Para qué:** elegir el fondo sin entrar a la configuración de Windows, con un gesto
que recuerde a la montaña del logo.

## Cómo se ve
- Miniaturas sueltas sobre el escritorio, sin caja, alineadas por la base.
- La elegida es la cima; hasta tres a cada lado bajan en tamaño. Más allá se desvanecen.
- Solo la cima lleva marco plateado. Debajo, una píldora con el nombre, la cuenta y
  «en uso», y un botón de ajustes.
- Colores del logo: plata `#ECEDF1`, bruma `#D3D6DD`, piedra `#5E626B`, tinta `#17191D`.

## Cómo se mueve
- Abrir: suben desde abajo, primero la cima y luego las laderas.
- Navegar: toda la cordillera se desplaza y cada imagen crece o baja hasta su sitio.
- Aplicar: la elegida llega a la cima, dice «en uso» y el pop-up se retira.
- Si Windows tiene las animaciones desactivadas, no hay movimiento.

## Qué se conserva
Permiso inicial, carpeta, atajo personalizable, posición arrastrable, teclado y mouse.

## Alternativas descartadas
- Pliegues (franjas en una placa) y Bruma (vista grande con niebla).
- Seguir en Tkinter: sin transparencia suave ni animación fluida. Se usa PySide6.

## Personalización (Ajustes)
- **Posición:** nueve lugares o arrastrarlo a cualquier sitio. El pop-up entra desde el
  borde más cercano; en medio de la pantalla aparece en su sitio.
- **Animación:** Cordillera, Rebote, Despliegue, Deslizar, Aparecer o Sin animación.
- **Velocidad:** de 0,25× a 3×. Cambia abrir, navegar y cerrar; las pausas para leer no.
- Cada cambio se guarda y se enseña al momento, sin quitarle el foco a Ajustes.

## Uso diario
- Icono junto al reloj: un clic abre el pop-up; clic derecho, el menú.
- Inicio con Windows: apagado de fábrica, se activa en Ajustes. Usa la clave `Run` del
  registro. La carpeta Inicio no sirve: el Python de Microsoft Store escribe ahí en una
  copia privada que Windows no lee.
- Si lo apagas en el Administrador de tareas, Ajustes lo muestra apagado.
