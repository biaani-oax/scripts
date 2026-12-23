// Motor de llaveros flexi. Lo usa flexi.py, que antepone los datos de cada nombre
// (JOINT, STYLE, FONT, LINKS...). Medidas en mm. Todo se imprime plano y sin soportes.
//
// LINKS[i] = [tipo, letra, escala, dx, dy, centro_x, medio_ancho, pivote_izq, pivote_der, argolla, acento]
//   tipo: "letra" | "corazon" | "estrella" | "cabeza" | "cola"     argolla: -1 izq, 0 no, 1 der
//
// En cada union el pivote es el origen: la HEMBRA es del eslabon izquierdo (crece hacia -x)
// y el MACHO es del derecho (crece hacia +x).

pieza = "todo";      // todo | base | letras | glifo
solo = -1;           // numero de eslabon, o -1 para todos
$fn = 48;

C = CLEARANCE;                               // holgura entre piezas moviles
inf = 100;

// ---------- Datos de cada union: [alto, ancho de brazos, retiro hembra, retiro macho] ----------
function datos(j) =
    j == "perno"   ? [7.2, 8.0, 1.0, 4.8] :
    j == "cadena"  ? [7.2, 8.4, 3.8, 3.8] :
    j == "rotula"  ? [6.0, 9.0, 4.4, 6.0 + C] :
    j == "bisagra" ? [7.2, 11.2, 4.2 + C, 4.2 + C] :
                     [7.2, 10.6, 4.2 + C, 4.2 + C];   // aro
HJ = datos(JOINT)[0];
JW = datos(JOINT)[1];
SL = datos(JOINT)[2];
SR = datos(JOINT)[3];

module caja(x0, x1, w, z0, z1) translate([x0, -w / 2, z0]) cube([x1 - x0, w, z1 - z0]);

// ========== 1. PERNO: pasador vertical en forma de reloj de arena ==========
P_PLACA = 5.2;  P_OJO = P_PLACA - C;  P_RO = 5.6;  P_CIN = 2.2;  P_PIE = 3.3;
module perno_perfil(e) {                     // e = holgura medida perpendicular a la pared
    h = P_PIE - P_CIN + 0.41 * e;
    translate([0, 0, -0.01]) cylinder(h = h + 0.01, r1 = P_PIE + 1.41 * e, r2 = P_CIN + e);
    cylinder(h = P_PLACA + 0.01, r = P_CIN + e);
    translate([0, 0, P_PLACA - h]) cylinder(h = h + 0.01, r1 = P_CIN + e, r2 = P_PIE + 1.41 * e);
}
module perno_h(ext) {
    perno_perfil(0);
    translate([0, 0, P_PLACA]) linear_extrude(HJ - P_PLACA) hull() {
        circle(r = 4);
        translate([-ext, -4]) square([1, 8]);
    }
}
module perno_m(ext) difference() {
    linear_extrude(P_OJO) union() {
        circle(r = P_RO);
        translate([0, -4]) square([ext, 8]);
    }
    perno_perfil(C);
}
module perno_corte_h() translate([0, 0, -1]) cylinder(h = P_PLACA + 1, r = P_RO + C);
module perno_corte_m() {
    translate([0, 0, P_OJO]) cylinder(h = HJ + C - P_OJO, r = 4 + C);
    perno_perfil(C);
}

// ========== 2. CADENA: dos eslabones cruzados a 45 grados ==========
K_T = 1.4;  K_R = 3.5;  K_E = K_T + C / 2 + 0.15;
module cadena_aro(ext, giro) intersection() {
    translate([0, 0, (K_R + K_T) * sin(45) - 0.3]) rotate([giro, 0, 0]) {
        translate([K_R - K_E, 0, 0]) rotate([0, 0, 90]) rotate_extrude(angle = 180, $fn = 36)
            translate([K_R, 0]) rotate(22.5) circle(r = K_T / cos(22.5), $fn = 8);
        for (s = [-1, 1]) translate([K_R - K_E - 0.01, s * K_R, 0]) rotate([0, 90, 0])
            rotate(22.5) cylinder(r = K_T / cos(22.5), h = max(0.1, ext - K_R + K_E), $fn = 8);
    }
    translate([-inf / 2, -inf / 2, 0]) cube(inf);
}
module cadena_m(ext) cadena_aro(ext, 45);
module cadena_h(ext) mirror([1, 0, 0]) cadena_aro(ext, -45);

// ========== 3. ROTULA: bola truncada dentro de un casquillo ==========
B_R = 4.0;  B_W = 1.4;  B_ANG = 49;
module bola(r) translate([0, 0, HJ / 2]) sphere(r = r, $fn = 40);
module rotula_m(ext) {
    intersection() { bola(B_R); caja(-9, 9, 18, 0, HJ); }
    caja(1.5, ext, 3.6, 0, HJ);      // empieza dentro de la bola, sin rozar el casquillo
}
module rotula_h(ext) linear_extrude(HJ) {
    circle(r = B_R + C + B_W);
    translate([-ext, -JW / 2]) square([ext, JW]);
}
module rotula_hueco() {                      // se resta de todo el eslabon hembra
    bola(B_R + C);
    translate([0, 0, -1]) linear_extrude(HJ + 1 + C) polygon([[0, 0],
        12 * [cos(B_ANG), -sin(B_ANG)], [12, 0], 12 * [cos(B_ANG), sin(B_ANG)]]);
}
module rotula_corte_m() translate([0, 0, -1]) cylinder(h = HJ + 1 + C, r = B_R + C + B_W + C);

// ========== 4. BISAGRA: conos horizontales, dobla hacia arriba y abajo ==========
G_K = 4.4;  G_EAR = 3.0;  G_CB = 2.6;  G_CT = 0.9;  G_CL = 1.9;
module nudillo(w, ext, s) {                  // cilindro acostado con pie plano y brazo
    translate([0, w / 2, 0]) rotate([90, 0, 0]) linear_extrude(w) hull() {
        translate([0, HJ / 2]) circle(r = HJ / 2);
        translate([-2, 0]) square([4, 1]);
    }
    if (s > 0) caja(0, ext, w, 0, HJ); else caja(-ext, 0, w, 0, HJ);
}
module conos(e) for (s = [0, 1]) mirror([0, s, 0]) translate([0, G_K / 2 - 0.01, HJ / 2])
    rotate([-90, 0, 0]) cylinder(h = G_CL + e, r1 = G_CB + e * 1.34, r2 = G_CT + e * 0.45);
module bisagra_m(ext) { nudillo(G_K, ext, 1); conos(0); }
module bisagra_h(ext) difference() {
    for (s = [-1, 1]) translate([0, s * (G_K / 2 + C + G_EAR / 2), 0]) nudillo(G_EAR, ext, -1);
    conos(C);
}

// ========== 5. ARO: anillo vertical colgado de una barra ==========
A_T = 3.4;  A_RI = 2.05;  A_BAR = 1.3;  A_LADO = 1.3;  A_EAR = 2.3;
module aro_m(ext) difference() {
    nudillo(A_T, ext, 1);
    translate([0, 0, HJ / 2]) rotate([90, 0, 0]) cylinder(h = A_T + 1, r = A_RI, center = true);
}
module aro_h(ext) {
    for (s = [-1, 1]) translate([0, s * (A_T / 2 + A_LADO + A_EAR / 2), 0]) nudillo(A_EAR, ext, -1);
    translate([0, 0, HJ / 2]) rotate([90, 0, 0]) rotate(22.5)
        cylinder(h = A_T + 2 * A_LADO + 1, r = A_BAR / cos(22.5), center = true, $fn = 8);
}

// ---------- Reparto segun la union ----------
module hembra(ext) {
    if (JOINT == "perno") perno_h(ext);
    else if (JOINT == "cadena") cadena_h(ext);
    else if (JOINT == "rotula") rotula_h(ext);
    else if (JOINT == "bisagra") bisagra_h(ext);
    else aro_h(ext);
}
module macho(ext) {
    if (JOINT == "perno") perno_m(ext);
    else if (JOINT == "cadena") cadena_m(ext);
    else if (JOINT == "rotula") rotula_m(ext);
    else if (JOINT == "bisagra") bisagra_m(ext);
    else aro_m(ext);
}
// Hueco que se abre en el cuerpo para que la union quepa y gire
module corte_h() {
    if (JOINT == "perno") perno_corte_h();
    else if (JOINT != "rotula") caja(-SL, 20, JW + 1.4, -1, HJ + C);
}
module corte_m() {
    if (JOINT == "perno") perno_corte_m();
    else if (JOINT == "rotula") rotula_corte_m();
    else caja(-20, SR, JW + 1.4, -1, HJ + C);
}

// ---------- Letras y figuras 2D ----------
module corazon(s) scale(s) translate([0, -0.06]) {
    for (m = [0, 1]) mirror([m, 0]) hull() {
        translate([0.24, 0.2]) circle(r = 0.27);
        translate([0, -0.48]) circle(r = 0.03);
        translate([0.02, 0.1]) circle(r = 0.03);
    }
}
module estrella(s) polygon([for (i = [0:9]) let(r = i % 2 ? 0.25 * s : 0.55 * s, a = 90 + 36 * i) r * [cos(a), sin(a)]]);
module glifo(k) {
    if (k[0] == "letra") translate([k[3], k[4]]) scale(k[2])
        offset(r = ROUND) offset(delta = -ROUND) text(k[1], size = 10, font = FONT, halign = "left", valign = "baseline");
    else if (k[0] == "corazon") corazon(GLYPH);
    else if (k[0] == "estrella") estrella(GLYPH);
}
module redondo(w, h, r) offset(r = r) square([w - 2 * r, h - 2 * r], center = true);

// Extrusion con orilla suave arriba y un chaflan minimo abajo (pie de elefante)
module suave(h, ch) {
    linear_extrude(0.3) offset(delta = -0.25) children();
    translate([0, 0, 0.3]) linear_extrude(h - 0.3 - ch) children();
    n = max(1, round(ch / 0.2));
    if (ch > 0) for (i = [1:n]) translate([0, 0, h - ch + (i - 1) * ch / n])
        linear_extrude(ch / n) offset(delta = -ch * (1 - cos(asin(i / n)))) children();
}

// ---------- Estilos: cuerpo (color 1) y relieve (color 2) ----------
module cuerpo2d(k) {
    if (k[0] == "cabeza" && STYLE == "oruga") {
        circle(r = 10);
        for (s = [-1, 1]) hull() { translate([s * 3.5, 8]) circle(r = 1.2); translate([s * 5.5, 13]) circle(r = 1.2); }
        for (s = [-1, 1]) translate([s * 5.5, 13]) circle(r = 2.2);
    } else if (k[0] == "cabeza") {           // dragon de perfil, mira a la izquierda
        offset(r = 0.8) offset(delta = -0.8) polygon([[11, -8], [11, 8], [15, 13], [6, 10.5], [7.5, 16], [0, 9],
            [-4, 6], [-10, 4.5], [-12, 1.5], [-11, -1.5], [-4, -3], [-11, -4.5], [-10, -7], [0, -8.5]]);
    } else if (k[0] == "cola") {
        offset(r = 0.8) offset(delta = -0.8) polygon([[-7, -7], [-7, 7], [-5, 11.5], [-1.5, 6], [1, 9], [3, 4.5], [8, 3.5], [8, -3.5], [2, -5]]);
    } else if (STYLE == "teclas" || STYLE == "ficha") redondo(16, 16, 2.4);
    else if (STYLE == "oruga") {
        circle(r = 8.5);
        for (s = [-1, 1]) translate([s * 3.4, -8.4]) circle(r = 1.9);
    } else if (STYLE == "dragon") {
        redondo(16, 16, 2.5);
        offset(r = 0.5) offset(delta = -0.5) { polygon([[-7.5, 6], [-1, 13], [1, 6]]); polygon([[0, 6], [6.5, 12], [7.5, 6]]); }
        for (s = [-1, 1]) translate([s * 4, -8]) scale([1, 0.8]) circle(r = 2.2);
    } else if (STYLE == "burbuja") offset(r = -1.2) offset(r = 1.2 + 2.4) glifo(k);
    else glifo(k);
}
module cuerpo(k) {
    if (STYLE == "teclas") {
        suave(HB - 3, 0) cuerpo2d(k);
        for (i = [0:4]) translate([0, 0, HB - 3 + i * 0.6]) linear_extrude(0.6)
            offset(delta = -0.25 - i * 0.22) cuerpo2d(k);
    }
    else if (STYLE == "letras") {
        linear_extrude(HB) cuerpo2d(k);
        if (k[10]) linear_extrude(3) offset(delta = -2) offset(delta = 2) glifo(k);   // une la tilde
    }
    else suave(HB, STYLE == "burbuja" ? 0.4 : 1.2) cuerpo2d(k);
}
module relieve2d(k) {
    if (k[0] == "cabeza" && STYLE == "oruga") {
        for (s = [-1, 1]) translate([s * 3.3, 2]) difference() { circle(r = 2); translate([0.6, 0.6]) circle(r = 0.75); }
        intersection() {
            translate([0, -0.5]) difference() { circle(r = 5.4); circle(r = 4.1); }
            translate([-4.2, -8]) square([8.4, 5]);
        }
    } else if (k[0] == "cabeza") {
        translate([-1.5, 3.2]) rotate(20) difference() { scale([1.3, 1]) circle(r = 2); circle(r = 0.7); }
        translate([-9.3, 2.2]) circle(r = 0.7);
        for (i = [0:2]) translate([1.8 + i * 2.3, -4.5]) rotate(-20) scale([0.6, 1]) circle(r = 1.6);
    } else if (k[0] == "cola") {
        for (i = [0:1]) translate([-3 + i * 3.4, 0]) scale([0.6, 1]) circle(r = 2.4 - i * 0.7);
    } else glifo(k);
}
module relieve(k) translate([0, 0, HB]) linear_extrude(HT) relieve2d(k);

module argolla(k, s) {
    x = k[6] + 3.4;
    scale([s, 1, 1]) difference() {
        linear_extrude(4.4) union() {
            translate([x, 0]) circle(r = 5.4);
            translate([0, -3.6]) square([x, 7.2]);
        }
        translate([x, 0, -1]) cylinder(h = 9, r = 2.7);
    }
}

// ---------- Un eslabon completo ----------
module eslabon(i) {
    k = LINKS[i];
    hay_i = i > 0;
    hay_d = i < len(LINKS) - 1;
    a = hay_i ? k[7] - k[5] : 0;             // pivotes relativos al centro del eslabon
    b = hay_d ? k[8] - k[5] : 0;
    x0 = hay_i ? a + SR : -1;
    x1 = hay_d ? b - SL : 1;
    m = (x0 + x1) / 2;
    translate([k[5], 0, 0]) difference() {
        union() {
            difference() {
                union() {
                    cuerpo(k);
                    caja(x0, x1, JW, 0, HJ);
                    if (abs(k[9])) argolla(k, k[9]);
                }
                if (hay_i) translate([a, 0, 0]) corte_m();
                if (hay_d) translate([b, 0, 0]) corte_h();
            }
            // los brazos entran al menos 1 mm en la columna central
            if (hay_i) translate([a, 0, 0]) macho(SR + min(3, x1 - x0));
            if (hay_d) translate([b, 0, 0]) hembra(SL + min(3, x1 - x0));
        }
        if (hay_d && JOINT == "rotula") translate([b, 0, 0]) rotula_hueco();
    }
}

if (pieza == "glifo") text(GLIFO, size = 10, font = FONT, halign = "left", valign = "baseline");
else for (i = [0:len(LINKS) - 1]) if (solo < 0 || solo == i) {
    if (pieza != "letras") color(COLOR1) eslabon(i);
    if (pieza != "base") color(COLOR2) translate([LINKS[i][5], 0, 0]) relieve(LINKS[i]);
}
