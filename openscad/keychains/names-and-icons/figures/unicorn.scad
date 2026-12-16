// Unicornio
module cabeza() hull() {
    translate([-0.06, 0.02]) circle(d = 0.48);
    translate([0.27, -0.19]) circle(d = 0.28);
}
module cuello() polygon([[-0.28, 0.05], [0.10, -0.12], [0.08, -0.48], [-0.36, -0.48]]);
module oreja() polygon([[-0.22, 0.17], [-0.21, 0.43], [-0.04, 0.24]]);
module cuerno() offset(r = 0.025) offset(delta = -0.025) polygon([[0.00, 0.21], [0.33, 0.49], [0.15, 0.14]]);
module crin() for (p = [[-0.27, 0.12, 0.22], [-0.34, -0.05, 0.22], [-0.37, -0.23, 0.22], [-0.37, -0.39, 0.19]])
    translate([p[0], p[1]]) circle(d = p[2]);
module silueta_u() { cabeza(); cuello(); oreja(); cuerno(); crin(); }
module tapa_u() difference() {
    silueta_u();
    difference() { borde(0.045) crin(); crin(); }
    difference() { borde(0.04) cuerno(); cuerno(); }
    translate([0.05, 0.02]) circle(d = 0.11);
    translate([0.30, -0.19]) circle(d = 0.065);
}
