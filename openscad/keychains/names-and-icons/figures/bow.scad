// Moño
module ala(s) scale([s, 1]) offset(r = 0.08) polygon([[0.03, 0.02], [0.40, 0.26], [0.40, -0.14], [0.03, -0.02]]);
module cinta(s) scale([s, 1]) polygon([[0.02, -0.02], [0.13, -0.02], [0.33, -0.40], [0.22, -0.36], [0.17, -0.47]]);
module nudo() translate([-0.09, -0.11]) offset(r = 0.04) square([0.18, 0.22]);
module silueta_u() { for (s = [-1, 1]) { ala(s); cinta(s); } nudo(); }
module tapa_u() difference() {
    silueta_u();
    difference() { borde(0.045) nudo(); nudo(); }
    for (s = [-1, 1]) scale([s, 1]) capsula([0.14, 0.04], [0.30, 0.10], 0.05);
}
