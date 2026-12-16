// Estrella kawaii
module silueta_u() translate([0, -0.03]) offset(r = 0.05) offset(delta = -0.02)
    polygon([for (i = [0:9]) let(q = i % 2 ? 0.27 : 0.50, a = 90 + 36 * i) [q * cos(a), q * sin(a)]]);
module tapa_u() difference() {
    silueta_u();
    for (x = [-0.11, 0.11]) translate([x, 0.02]) circle(d = 0.10);
    translate([0, -0.07]) difference() {
        circle(d = 0.20); circle(d = 0.11);
        translate([-0.2, 0]) square([0.4, 0.2]);
    }
}
