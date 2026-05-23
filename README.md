Este programa funciona en pygame, tienes que presionar 1, 2 o 3 para cambiar el criterio que usar a la hora del analisis. cuando presionas la g en el menú, se genera el mapa de 8 nodos
Una vez estas en el mapa, se genera tambien una carretera en mal estado por la que se consume más gasolina al conducir. La r vuelve a generar el mapa.
Si le das a ejecutar, hay un pequeño minijuego de 6 partes en el que tienes que esquivar objetos que bajan, como si fueras esquivando coches.
Estas secciones duran hasta 12 segundos en función de que tan largos sean los caminos. (la longitud de cada arista es aleatoria cada vez que se regenera el mapa)
Al ganar o perder se genera un archivo csv que enseña la mayoría de estadisticas relevantes, como por ejemplo el metodo mas rápido de los dos.
En el caso que nearest neighbor sea igual de bueno que backtracking el csv va a mostrar por defecto nearest neighbor.
