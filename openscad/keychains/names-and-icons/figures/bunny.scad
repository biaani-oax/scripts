// Conejito kawaii
module cara() translate([0, -0.18]) scale([1, 0.82]) circle(d = 0.72);
module oreja(s) scale([s, 1]) capsula([0.13, 0.05], [0.21, 0.40], 0.20);
module silueta_u() { cara(); oreja(1); oreja(-1); }
module tapa_u() difference() {
    silueta_u();
    for (s = [-1, 1]) scale([s, 1]) {
        capsula([0.15, 0.17], [0.205, 0.38], 0.065);                              // interior oreja
        translate([0.13, -0.15]) circle(d = 0.10);                                // ojos
        translate([0.22, -0.25]) scale([1.4, 1]) circle(d = 0.06);                // mejillas
        arco([0.045, -0.27], 0.045, 190, 350, 0.04);                              // boca ω
    }
    translate([0, -0.22]) scale([1.2, 0.8]) circle(d = 0.07);                     // nariz
}
