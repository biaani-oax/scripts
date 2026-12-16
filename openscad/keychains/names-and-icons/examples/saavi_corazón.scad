/* ============================================================
   Plantilla Biaani - Letrero con nombre + corazón
   Para Bambu Studio (A1 + AMS)

   Cómo usar:
   1. Abre la ventana del Personalizador (Ventana > Personalizador).
   2. Cambia texto, fuente, tamaños.
   3. Para imprimir en colores exporta 3 STL, uno por pieza:
        pieza = "base"     -> F6 -> Exportar STL -> base.stl
        pieza = "letras"   -> F6 -> Exportar STL -> letras.stl
        pieza = "corazon"  -> F6 -> Exportar STL -> corazon.stl
   4. Arrastra los 3 STL juntos a Bambu Studio y cuando pregunte,
      di que SÍ a cargarlos como un solo objeto con varias partes.
   ============================================================ */

/* [Texto] */
texto = "Saavi";
// Nombre exacto de la fuente (Ayuda > Lista de fuentes). Ej: "Arial:style=Bold"
fuente = "Charline:style=Regular";
tamano_texto = 12;     // [6:0.5:40]
espaciado = 1.0;       // [0.8:0.05:1.5]

/* [Corazón] */
poner_corazon = true;
ancho_corazon = 14;    // [4:0.5:40]
// Distancia desde el inicio del texto al centro del corazón. -1 = automática
corazon_x = -1;
// Mueve el corazón arriba/abajo
corazon_y = 0;         // [-20:0.5:20]
// true = solo la tapa del corazón es roja (2 cambios de color en total)
corazon_solo_tapa = true;

/* [Base] */
// capsula = rectángulo redondeado automático | contorno = sigue la forma de las letras
forma_base = "contorno"; // [capsula, contorno]
margen = 2;            // [1:0.5:15]
// Solo para "contorno": rellena huecos entre letras
cierre = .5;            // [0:0.5:6]
alto_base = 2.2;       // [0.6:0.2:10]
argolla = true;
diametro_argolla = 5;  // [3:0.5:10]

/* [Alturas] */
alto_letras = 1.2;    // [0.4:0.2:5]
extra_corazon = 0.8;   // [0.2:0.2:3]

/* [Exportar] */
pieza = "todo";        // [todo, base, letras, corazon]

/* [Oculto] */
$fn = 64;

// Posición automática del corazón (aproximada; ajústala si queda lejos o encimado)
cx = corazon_x >= 0
     ? corazon_x
     : len(texto) * tamano_texto * 0.62 * espaciado + ancho_corazon * 0.7;

// ---------- Formas 2D ----------
module texto2d()
    text(texto, size = tamano_texto, font = fuente, spacing = espaciado,
         halign = "left", valign = "center");

module corazon2d(s) {
    r = s * 0.28;
    punta = [0, -s * 0.5];
    hull() { translate([-r * 0.9, r * 0.5]) circle(r); translate(punta) circle(0.01); }
    hull() { translate([ r * 0.9, r * 0.5]) circle(r); translate(punta) circle(0.01); }
}

module corazon_pos() translate([cx, corazon_y]) corazon2d(ancho_corazon);

module contenido2d() {
    texto2d();
    if (poner_corazon) corazon_pos();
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

module pieza_letras()
    color("white") translate([0, 0, alto_base]) linear_extrude(alto_letras) {
        texto2d();
        // La parte baja del corazón va en blanco junto con las letras
        if (poner_corazon && corazon_solo_tapa) corazon_pos();
    }

module pieza_corazon()
    if (poner_corazon) color("red") {
        if (corazon_solo_tapa)
            translate([0, 0, alto_base + alto_letras])
                linear_extrude(extra_corazon) corazon_pos();
        else
            translate([0, 0, alto_base])
                linear_extrude(alto_letras + extra_corazon) corazon_pos();
    }

// ---------- Salida ----------
if (pieza == "todo")         { pieza_base(); pieza_letras(); pieza_corazon(); }
else if (pieza == "base")    pieza_base();
else if (pieza == "letras")  pieza_letras();
else if (pieza == "corazon") pieza_corazon();
