// Perrito feliz
module cara() translate([0, -0.03]) scale([0.92, 1]) circle(d = 0.78);
module orejas() for (s = [-1, 1]) scale([s, 1]) translate([0.33, 0.07]) rotate(22) scale([0.55, 1]) circle(d = 0.56);
module silueta_u() { cara(); orejas(); }
module tapa_u() difference() {
    silueta_u();
    difference() { borde(0.045) orejas(); orejas(); }
    for (x = [-0.095, 0.095]) translate([x, 0.0]) circle(d = 0.095);              // ojos
    translate([0, -0.11]) scale([1.3, 0.85]) circle(d = 0.12);                    // nariz
    arco([0, -0.15], 0.11, 210, 330, 0.045);                                      // sonrisa
    translate([0, -0.28]) scale([0.8, 1]) circle(d = 0.10);                       // lengua
}
