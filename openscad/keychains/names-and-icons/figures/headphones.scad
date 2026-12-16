// Audífonos
module diadema() translate([0, -0.02]) difference() {
    circle(d = 0.94);
    circle(d = 0.66);
    translate([-0.5, -0.5]) square([1, 0.5]);
}
module oreja(s) scale([s, 1]) translate([0.25, -0.36]) offset(r = 0.08) square([0.09, 0.28]);
module silueta_u() { diadema(); oreja(1); oreja(-1); }
module tapa_u() difference() {
    silueta_u();
    for (s = [-1, 1]) scale([s, 1]) capsula([0.33, -0.33], [0.33, -0.11], 0.05);
}
