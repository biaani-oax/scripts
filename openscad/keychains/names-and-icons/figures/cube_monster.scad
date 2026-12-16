// Monstruito de bloques (original)
module silueta_u() {
    translate([-0.40, -0.45]) square([0.80, 0.70]);
    for (x = [-0.32, 0.18]) translate([x, 0.20]) square([0.14, 0.27]);
}
module tapa_u() difference() {
    silueta_u();
    for (x = [-0.27, 0.09]) translate([x, -0.08]) square([0.18, 0.18]);
    translate([-0.18, -0.32]) square([0.36, 0.11]);
    for (x = [-0.09, 0.03]) translate([x, -0.33]) square([0.06, 0.06]);
}
