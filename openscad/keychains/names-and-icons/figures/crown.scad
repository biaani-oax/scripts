// Corona de princesa
module pico() polygon([[-0.40, -0.20], [-0.45, 0.24], [-0.20, 0.03], [0, 0.34], [0.20, 0.03], [0.45, 0.24], [0.40, -0.20]]);
module silueta_u() {
    pico();
    for (p = [[-0.44, 0.26], [0, 0.36], [0.44, 0.26]]) translate(p) circle(d = 0.13);
    translate([-0.40, -0.36]) square([0.80, 0.20]);
}
module tapa_u() difference() {
    silueta_u();
    translate([-0.5, -0.20]) square([1, 0.055]);
    translate([0, 0.02]) rotate(45) square(0.12, center = true);
    for (x = [-0.23, 0.23]) translate([x, -0.08]) circle(d = 0.09);
}
