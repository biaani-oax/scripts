// Plantilla común. La usan los .scad que genera llaveros.py
texto = "Saavi";
fuente = "Charline:style=Regular";
tamano_texto = 12;
espaciado = 1.0;
ancho_figura = 14;
figura_x = 45;
argolla_x = -4.5;
forma_base = "contorno";   // contorno | capsula
margen = 2;
cierre = 0.5;
alto_base = 1.6;
alto_letras = 1.6;
extra_figura = 0.4;
diametro_argolla = 5;
pieza = "todo";            // todo | base | letras | figura
$fn = 64;

// ---------- Ayudas para las figuras (medidas de -0.5 a 0.5) ----------
module capsula(a, b, w) hull() { translate(a) circle(d = w); translate(b) circle(d = w); }
module borde(g = 0.045) difference() { offset(delta = g) children(); children(); }
// Línea curva que pasa por varios puntos
module trazo(pts, w) for (i = [0:len(pts) - 2]) hull() {
    translate(pts[i]) circle(d = w);
    translate(pts[i + 1]) circle(d = w);
}
// Arco de circunferencia (sonrisas, mejillas): centro, radio, ángulos inicial y final
module arco(c, r, a0, a1, w) trazo([for (i = [0:12]) let(a = a0 + (a1 - a0) * i / 12) c + r * [cos(a), sin(a)]], w);

// ---------- Formas 2D ----------
module texto2d()
    text(texto, size = tamano_texto, font = fuente, spacing = espaciado,
         halign = "left", valign = "center");
module figura_pos() translate([figura_x, 0]) scale(ancho_figura) children();
module contenido2d() { texto2d(); figura_pos() silueta_u(); }
module base2d() difference() {
    union() {
        if (forma_base == "capsula") hull() offset(r = margen) contenido2d();
        else offset(r = margen) offset(r = -cierre) offset(delta = cierre) contenido2d();
        translate([argolla_x, 0]) circle(d = diametro_argolla + 6);
    }
    translate([argolla_x, 0]) circle(d = diametro_argolla);
}

// ---------- Piezas 3D ----------
module pieza_base() color("black") linear_extrude(alto_base) base2d();
module pieza_letras() color("green") translate([0, 0, alto_base])
    linear_extrude(alto_letras) contenido2d();
module pieza_figura() color("red") translate([0, 0, alto_base + alto_letras])
    linear_extrude(extra_figura) figura_pos() tapa_u();

if (pieza == "todo") { pieza_base(); pieza_letras(); pieza_figura(); }
else if (pieza == "base") pieza_base();
else if (pieza == "letras") pieza_letras();
else if (pieza == "figura") pieza_figura();
else if (pieza == "medir_texto") texto2d();
// Solo la franja de la argolla: una cola baja (J, g, y) no debe alejarla
else if (pieza == "medir_argolla") intersection() {
    texto2d();
    translate([-500, -diametro_argolla / 2 - 0.5]) square([1000, diametro_argolla + 1]);
}
else if (pieza == "medir_figura") scale(ancho_figura) silueta_u();
