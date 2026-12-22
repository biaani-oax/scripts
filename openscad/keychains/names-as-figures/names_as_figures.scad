// Llavero palabra + figura: visto desde arriba es la figura, visto de frente se lee la palabra.
// Se puede abrir solo en OpenSCAD (Window > Customizer) o generar con names_as_figures.py,
// que además mide la palabra para centrarla y sostener puntos y acentos.

/* [Word and figure] */
word = "SAAVI";
figure = "heart";                  // [heart, star, letter]  (las de figures/ se usan desde el .py)
font = "URW Bookman:style=Demi";    // [URW Bookman:style=Demi, DejaVu Serif:style=Bold, DejaVu Sans:style=Bold, Ubuntu Sans:style=ExtraBold, Liberation Sans:style=Bold]
// extra stroke thickness, in % of the letter size
weight = 3;                        // [0:0.5:8]
// 1 = normal spacing between letters
spacing = 1;                       // [0.8:0.02:1.3]

/* [Size in mm] */
width = 46;                        // [30:1:120]
letter_height = 11.6;              // [6:0.2:30]
base_height = 2;                   // [1:0.2:5]

/* [Keychain] */
keychain = "ring";                 // [ring, chain, none]
// second plate on top of the letters (print it standing, not flat)
cover = false;
ring_hole = 4.5;                   // [3:0.5:8]
chain_links = 6;                   // [2:1:20]

/* [Hidden] */
show = "all";       // all, base, letters | 2D para medir: profile, drawn
shift = [-width / 2, -0.5];   // lugar y alto exactos de la palabra (los calcula el .py)
stretch = 1;
posts = [];         // [x, z abajo, z arriba, ancho] sostienen puntos y acentos (los calcula el .py)
anchor = [];        // punto de la orilla donde va la argolla (la figura "letter" lo necesita)
turn = 0;           // giro de la figura para que la palabra corra por la parte más ancha (lo calcula el .py)
fit = [width / 46, 0, 0];   // escala y centro de la figura ya girada (los calcula el .py)
crop = [];          // [x0, y0, x1, y1] recorta la figura para que tenga dónde pararse al imprimir
clip = [];          // [x0, x1, z0, z1] solo ese pedazo: para darle otro color
$fn = 64;

sink = 0.5;         // las letras entran esto en la base: así las redondas (S, O) pegan bien

// ---------- Figuras 2D ----------
function bezier(p, n = 24) = [for (i = [0:n - 1]) let (t = i / n, u = 1 - t)
    u*u*u*p[0] + 3*u*u*t*p[1] + 3*u*t*t*p[2] + t*t*t*p[3]];

module heart() {
    half = concat(
        bezier([[0, 11], [2.6, 16.6], [7.4, 20.7], [12.7, 20.7]]),
        bezier([[12.7, 20.7], [18.6, 20.7], [23, 15.8], [23, 9.4]]),
        bezier([[23, 9.4], [23, -1.2], [11, -8], [2.4, -16.9]]),
        bezier([[2.4, -16.9], [1.7, -17.5], [0.9, -17.75], [0, -17.75]]), [[0, -17.75]]);
    polygon(half);
    mirror([1, 0]) polygon(half);
}

module star() {
    r = 23.4;
    resize([46, 0], auto = true) offset(1.2) offset(delta = -1.2)
        polygon([for (i = [0:9]) let (a = 90 + 36 * i, q = i % 2 ? r * 0.56 : r) [q * cos(a), q * sin(a)]]);
}

module letter()     // la primera letra de la palabra
    resize([46, 46]) offset(0.4) text(word[0], size = 10, font = font, halign = "center", valign = "center");

module outline() intersection() {
    translate([fit[1], fit[2]]) rotate(turn) scale(fit[0]) drawn();
    if (len(crop) == 4) translate([crop[0], crop[1]]) square([crop[2] - crop[0], crop[3] - crop[1]]);
    else square(20 * width, center = true);
}

module drawn() {
    if (figure == "star") star();
    else if (figure == "letter") letter();
    else if (figure == "heart") heart();
    else library_figure();
}

// Figuras de figures/: el .scad que genera names_as_figures.py las conecta aquí
module library_figure() heart();
function library_ring() = [16.2, 19, 70];

// dónde sale la argolla: [x, y, ángulo hacia afuera], primero en el dibujo y luego ya girada
function drawn_exit() =
    len(anchor) > 1 ? [anchor[0], anchor[1], len(anchor) > 2 ? anchor[2] : 90] :
    figure == "heart" ? [16.2, 19, 70] :
    figure == "star" ? [0, 23, 90] :
    figure == "letter" ? [0, 22, 90] : library_ring();
function exit_point() = let (e = drawn_exit() , x = e[0] * fit[0], y = e[1] * fit[0])
    [x * cos(turn) - y * sin(turn) + fit[1], x * sin(turn) + y * cos(turn) + fit[2], e[2] + turn];

// ---------- Palabra vista de frente (x, z), z = 0 es la cara de arriba de la base ----------
module profile() {
    translate(shift) scale([1, stretch]) resize([width, letter_height + sink])
        offset(weight / 10) text(word, size = 10, font = font, spacing = spacing, valign = "bottom");
    for (p = posts) translate([p[0] - p[3] / 2, p[1]]) square([p[3], p[2] - p[1]]);
}

module letters() translate([0, 0, base_height]) intersection() {
    linear_extrude(letter_height + 1) outline();
    rotate([90, 0, 0]) translate([0, 0, -width]) linear_extrude(2 * width, convexity = 10)
        intersection() {
            profile();
            translate([-width, 0]) square([2 * width, letter_height + 1]);
        }
}

// ---------- Argolla y cadena ----------
wall = 2.4;
module ring() {
    e = exit_point();
    r = ring_hole / 2 + wall;
    translate([e[0], e[1]]) rotate(e[2]) linear_extrude(base_height) difference() {
        hull() { translate([ring_hole / 2 + 1.4, 0]) circle(r); translate([-1.5, 0]) circle(r * 0.8); }
        translate([ring_hole / 2 + 1.4, 0]) circle(d = ring_hole);
    }
}

// Cadena que se imprime ya armada: eslabones a +45 y -45 grados, todos apoyados en la cama
wire = 2; link_w = 8; link_l = 13; pitch = 8; axis_z = 2.75;
module link() {
    a = (link_l - link_w) / 2; c = (link_w - wire) / 2;
    for (s = [0, 180]) rotate(s) {
        translate([a, 0]) rotate(-90) rotate_extrude(angle = 180, $fn = 48) translate([c, 0]) rotate(22.5) circle(d = wire / cos(22.5), $fn = 8);
        translate([-a, c]) rotate([0, 90, 0]) linear_extrude(2 * a) rotate(22.5) circle(d = wire / cos(22.5), $fn = 8);
    }
}
module chain() {
    e = exit_point();
    translate([e[0], e[1]]) rotate(e[2]) {
        // bloque que funde el primer eslabón con la figura
        hull() {
            translate([-3, -3.4]) cube([3, 6.8, base_height]);
            translate([0, -3]) cube([2.6, 6, axis_z + 1.4]);
        }
        intersection() {
            for (i = [0:chain_links - 1]) translate([link_l / 2 + 0.6 + i * pitch, 0, axis_z])
                rotate([i % 2 ? 45 : -45, 0, 0]) link();
            translate([-50, -50, 0]) cube([1000, 100, 50]);
        }
    }
}

module base() {
    linear_extrude(base_height) outline();
    if (cover) translate([0, 0, base_height + letter_height - 0.4]) linear_extrude(base_height) outline();
    if (keychain == "ring") ring();
    if (keychain == "chain") chain();
}

if (show == "raw") offset(weight / 10) text(word, size = 10, font = font, spacing = spacing);
else if (show == "profile") profile();
else if (show == "drawn") drawn();
else if (len(clip) == 4) intersection() {
    pieces();
    translate([clip[0], -500, clip[2]]) cube([clip[1] - clip[0], 1000, clip[3] - clip[2]]);
}
else pieces();

module pieces() {
    if (show != "letters") color("white") render(convexity = 10) base();
    if (show != "base") color("crimson") render(convexity = 10) letters();   // render: la vista rápida (F5) sale limpia
}
