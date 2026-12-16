// Peón de ajedrez
module silueta_u() {
    translate([0, 0.29]) circle(d = 0.40);
    capsula([-0.19, 0.08], [0.19, 0.08], 0.13);
    polygon([[-0.10, 0.08], [0.10, 0.08], [0.24, -0.33], [-0.24, -0.33]]);
    capsula([-0.27, -0.39], [0.27, -0.39], 0.20);
}
module tapa_u() difference() {
    silueta_u();
    for (y = [0.145, 0.01, -0.29]) translate([-0.4, y]) square([0.8, 0.045]);
}
