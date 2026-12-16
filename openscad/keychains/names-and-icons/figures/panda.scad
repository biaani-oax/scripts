// Panda kawaii
module silueta_u() {
    translate([0, -0.05]) scale([1, 0.90]) circle(d = 0.92);
    for (x = [-0.31, 0.31]) translate([x, 0.31]) circle(d = 0.34);
}
module mancha(s) scale([s, 1]) translate([0.18, -0.06]) rotate(30) scale([0.8, 1]) circle(d = 0.25);
module ojo(s) scale([s, 1]) translate([0.17, -0.05]) circle(d = 0.10);
module brillo(s) scale([s, 1]) translate([0.155, -0.03]) circle(d = 0.035);
module tapa_u() difference() {
    silueta_u();
    for (x = [-0.31, 0.31]) difference() { translate([x, 0.31]) circle(d = 0.20); translate([0, -0.05]) circle(d = 0.92); }
    for (s = [-1, 1]) difference() { mancha(s); difference() { ojo(s); brillo(s); } }   // mancha con ojo y brillo
    translate([0, -0.19]) scale([1.3, 0.85]) circle(d = 0.10);                    // nariz
    for (s = [-1, 1]) scale([s, 1]) arco([0.045, -0.25], 0.045, 190, 350, 0.04); // boca ω
}
