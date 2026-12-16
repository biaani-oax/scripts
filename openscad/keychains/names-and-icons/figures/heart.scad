// Corazón
module silueta_u() {
    hull() { translate([-0.25, 0.14]) circle(d = 0.54); translate([0, -0.47]) circle(0.01); }
    hull() { translate([ 0.25, 0.14]) circle(d = 0.54); translate([0, -0.47]) circle(0.01); }
}
module tapa_u() silueta_u();
