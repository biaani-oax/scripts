// Flor
module silueta_u() {
    for (i = [0:5]) rotate(60 * i) translate([0, 0.30]) circle(d = 0.40);
    circle(d = 0.45);
}
module tapa_u() difference() {
    silueta_u();
    difference() { circle(d = 0.45); circle(d = 0.31); }
    for (i = [0:5]) rotate(60 * i + 30) capsula([0, 0.2], [0, 0.6], 0.05);
}
