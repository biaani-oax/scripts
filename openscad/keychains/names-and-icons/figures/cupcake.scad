// Cupcake
module crema() {
    for (p = [[-0.25, -0.02, 0.32], [0.25, -0.02, 0.32], [0, 0.0, 0.40], [-0.12, 0.16, 0.30], [0.12, 0.16, 0.30], [0, 0.28, 0.22]])
        translate([p[0], p[1]]) circle(d = p[2]);
}
module cereza() translate([0, 0.41]) circle(d = 0.17);
module molde() polygon([[-0.33, -0.13], [0.33, -0.13], [0.23, -0.47], [-0.23, -0.47]]);
module silueta_u() { crema(); cereza(); molde(); }
module tapa_u() difference() {
    silueta_u();
    translate([-0.5, -0.19]) square([1, 0.055]);
    difference() { borde(0.045) cereza(); cereza(); }
    for (x = [-0.13, 0, 0.13]) capsula([x, -0.24], [x * 0.75, -0.50], 0.045);
    for (p = [[-0.17, 0.03, 40], [0.15, 0.06, -35], [0.01, 0.19, 10]])
        translate([p[0], p[1]]) rotate(p[2]) capsula([-0.035, 0], [0.035, 0], 0.05);
}
