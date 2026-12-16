// Mariposa
module alas() for (s = [-1, 1]) scale([s, 1]) {
    translate([0.25, 0.16]) rotate(35) scale([1, 0.78]) circle(d = 0.52);
    translate([0.21, -0.22]) rotate(-35) scale([1, 0.75]) circle(d = 0.40);
}
module cuerpo() capsula([0, -0.30], [0, 0.22], 0.11);
module antenas() for (s = [-1, 1]) scale([s, 1]) {
    capsula([0, 0.22], [0.11, 0.44], 0.05);
    translate([0.11, 0.44]) circle(d = 0.10);
}
module silueta_u() { alas(); cuerpo(); antenas(); }
module tapa_u() difference() {
    silueta_u();
    borde(0.04) cuerpo();
    for (s = [-1, 1]) scale([s, 1]) {
        translate([0.27, 0.17]) circle(d = 0.17);
        translate([0.21, -0.22]) circle(d = 0.11);
    }
}
