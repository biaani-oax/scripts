// Boba tea kawaii
module vaso() offset(r = 0.04) polygon([[-0.26, 0.06], [0.26, 0.06], [0.20, -0.44], [-0.20, -0.44]]);
module borde_vaso() capsula([-0.31, 0.10], [0.31, 0.10], 0.09);
module domo() intersection() { translate([0, 0.10]) circle(r = 0.25); translate([-0.5, 0.10]) square([1, 0.5]); }
module popote() capsula([0.03, 0.15], [0.15, 0.47], 0.10);
module silueta_u() { vaso(); borde_vaso(); domo(); popote(); }
module tapa_u() difference() {
    silueta_u();
    translate([-0.5, 0.135]) square([1, 0.04]);                           // tapa
    translate([-0.5, 0.025]) square([1, 0.04]);                           // borde
    for (x = [-0.09, 0.09]) translate([x, -0.08]) circle(d = 0.075);      // ojos
    arco([0, -0.10], 0.055, 200, 340, 0.045);                             // sonrisa
    for (x = [-0.18, 0.18]) translate([x, -0.15]) scale([1.4, 1]) circle(d = 0.055);   // mejillas
    for (p = [[-0.12, -0.36], [0, -0.38], [0.12, -0.36], [-0.06, -0.28], [0.06, -0.28]])
        translate(p) circle(d = 0.075);                                   // perlas
}
