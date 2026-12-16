/* ============================================================
   Plantilla Biaani - Letrero con nombre + corazón coreano
   Para Bambu Studio (A1 + AMS)

   Cómo usar:
   1. Abre la ventana del Personalizador (Ventana > Personalizador).
   2. Cambia texto, fuente, tamaños.
   3. Para imprimir en colores exporta 4 STL, uno por pieza:
        pieza = "base"     -> F6 -> Exportar STL -> base.stl
        pieza = "letras"   -> F6 -> Exportar STL -> letras.stl
        pieza = "figura"   -> F6 -> Exportar STL -> figura.stl
        pieza = "detalle"  -> F6 -> Exportar STL -> detalle.stl
   4. Arrastra los 4 STL juntos a Bambu Studio y cuando pregunte,
      di que SÍ a cargarlos como un solo objeto con varias partes.

   Colores sugeridos: base = negro, letras = blanco, figura = amarillo, detalle = rojo
   ============================================================ */

/* [Texto] */
texto = "Saavi";
// Nombre exacto de la fuente (Ayuda > Lista de fuentes). Ej: "Arial:style=Bold"
fuente = "Charline:style=Regular";
tamano_texto = 12;     // [6:0.5:40]
espaciado = 1.0;       // [0.8:0.05:1.5]

/* [Figura] */
poner_figura = true;
ancho_figura = 23;     // [10:0.5:50]
// Distancia desde el inicio del texto al centro de la figura. -1 = automática
figura_x = -1;
// Mueve la figura arriba/abajo
figura_y = 0;          // [-20:0.5:20]

/* [Base] */
// capsula = rectángulo redondeado automático | contorno = sigue la forma de las letras
forma_base = "contorno"; // [capsula, contorno]
margen = 2;            // [1:0.5:15]
// Solo para "contorno": rellena huecos entre letras
cierre = .5;            // [0:0.5:6]
alto_base = 3;         // [0.6:0.2:10]
argolla = true;
diametro_argolla = 5;  // [3:0.5:10]

/* [Alturas] */
alto_letras = 0.8;    // [0.4:0.2:5]
extra_figura = 0.4;   // [0.2:0.2:3]

/* [Exportar] */
pieza = "todo";        // [todo, base, letras, figura, detalle]

/* [Oculto] */
$fn = 64;

// Posición automática de la figura (aproximada; ajústala si queda lejos o encimada)
cx = figura_x >= 0
     ? figura_x
     : len(texto) * tamano_texto * 0.62 * espaciado + ancho_figura * 0.40;

// ---------- Ayudas de dibujo (medidas en proporción 0..1) ----------
module capsula(a, b, w) hull() {
    translate(a) circle(d = w);
    translate(b) circle(d = w);
}
// Línea de separación alrededor de una forma
module borde(g = 0.035) difference() { offset(delta = g) children(); children(); }

// ---------- corazón coreano ----------
// Corazón coreano: pulgar e índice cruzados con un corazoncito arriba
module corazon_u() {
    hull() { translate([-0.09, 0.36]) circle(d = 0.21); translate([0, 0.14]) circle(0.005); }
    hull() { translate([ 0.09, 0.36]) circle(d = 0.21); translate([0, 0.14]) circle(0.005); }
}
module pulgar() capsula([-0.17, -0.23], [ 0.14, 0.11], 0.17);
module indice() capsula([ 0.06, -0.25], [-0.16, 0.11], 0.16);
module puno(i) capsula([0.04, -0.17 - 0.12 * i], [0.27 - 0.02 * i, -0.12 - 0.12 * i], 0.13);
module palma() hull() {
    for (p = [[-0.17, -0.24], [0.14, -0.20], [-0.11, -0.40], [0.13, -0.40]])
        translate(p) circle(d = 0.19);
}
module mano() { pulgar(); indice(); for (i = [0:2]) puno(i); palma(); }
module silueta_u() { mano(); corazon_u(); }
module tapa_u() difference() {
    mano();
    offset(delta = 0.04) corazon_u();
    borde() pulgar();
    difference() { union() for (i = [0:2]) borde() puno(i); pulgar(); indice(); }
    difference() { borde() indice(); pulgar(); }
}
module detalle_u() corazon_u();

// ---------- Formas 2D ----------
module texto2d()
    text(texto, size = tamano_texto, font = fuente, spacing = espaciado,
         halign = "left", valign = "center");

module silueta2d(s) scale(s) silueta_u();
module tapa2d(s) scale(s) tapa_u();
module detalle2d(s) scale(s) detalle_u();

module figura_pos() translate([cx, figura_y]) children();

module contenido2d() {
    texto2d();
    if (poner_figura) figura_pos() silueta2d(ancho_figura);
}

pos_argolla = [-margen - diametro_argolla / 2, 0];

module base2d() {
    difference() {
        union() {
            if (forma_base == "capsula")
                hull() offset(r = margen) contenido2d();
            else
                offset(r = margen) offset(r = -cierre) offset(delta = cierre) contenido2d();
            if (argolla)
                translate(pos_argolla) circle(d = diametro_argolla + 6);
        }
        if (argolla) translate(pos_argolla) circle(d = diametro_argolla);
    }
}

// ---------- Piezas 3D ----------
module pieza_base()
    color("black") linear_extrude(alto_base) base2d();

// La silueta de la figura va en blanco junto con las letras
module pieza_letras()
    color("white") translate([0, 0, alto_base]) linear_extrude(alto_letras) {
        texto2d();
        if (poner_figura) figura_pos() silueta2d(ancho_figura);
    }

// Solo la tapa lleva color; las líneas dejan ver el blanco de abajo
module pieza_figura()
    if (poner_figura) color("yellow")
        translate([0, 0, alto_base + alto_letras])
            linear_extrude(extra_figura) figura_pos() tapa2d(ancho_figura);

module pieza_detalle()
    if (poner_figura) color("red")
        translate([0, 0, alto_base + alto_letras])
            linear_extrude(extra_figura) figura_pos() detalle2d(ancho_figura);

// ---------- Salida ----------
if (pieza == "todo")         { pieza_base(); pieza_letras(); pieza_figura(); pieza_detalle(); }
else if (pieza == "base")    pieza_base();
else if (pieza == "letras")  pieza_letras();
else if (pieza == "figura")  pieza_figura();
else if (pieza == "detalle") pieza_detalle();
