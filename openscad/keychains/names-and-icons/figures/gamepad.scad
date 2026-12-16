// Control de videojuegos
module silueta_u() {
    hull() for (x = [-0.25, 0.25]) translate([x, 0.06]) circle(d = 0.46);
    for (s = [-1, 1]) scale([s, 1]) capsula([0.29, 0.02], [0.37, -0.22], 0.27);
}
module tapa_u() difference() {
    silueta_u();
    translate([-0.23, 0.07]) { square([0.22, 0.075], center = true); square([0.075, 0.22], center = true); }
    for (p = [[0.23, 0.15], [0.23, -0.01], [0.15, 0.07], [0.31, 0.07]]) translate(p) circle(d = 0.085);
}
