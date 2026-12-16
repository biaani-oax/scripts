// Gatito kawaii
module silueta_u() {
    translate([0, -0.06]) scale([1, 0.84]) circle(d = 0.96);
    for (s = [-1, 1]) scale([s, 1]) polygon([[0.12, 0.25], [0.43, 0.48], [0.46, 0.05]]);
}
module tapa_u() difference() {
    silueta_u();
    for (s = [-1, 1]) scale([s, 1]) {
        translate([0.17, -0.04]) scale([0.85, 1]) circle(d = 0.14);                   // ojos
        translate([0.28, -0.17]) scale([1.4, 1]) circle(d = 0.06);                    // mejillas
        capsula([0.34, -0.06], [0.50, -0.03], 0.04);                                  // bigotes
        capsula([0.34, -0.12], [0.50, -0.14], 0.04);
        arco([0.05, -0.17], 0.05, 190, 350, 0.045);                                   // boca ω
        polygon([[0, -0.12], [0.04, -0.09], [0, -0.08]]);                             // nariz
    }
}
