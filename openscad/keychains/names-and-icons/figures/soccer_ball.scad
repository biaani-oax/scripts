// Balón de fútbol
module pentagono(r, giro) rotate(giro) circle(r = r, $fn = 5);
module silueta_u() circle(d = 1);
module tapa_u() intersection() {
    circle(d = 1);
    union() {
        pentagono(0.18, 90);
        for (i = [0:4]) rotate(72 * i) {
            capsula([0, 0.15], [0, 0.38], 0.055);
            translate([0, 0.48]) pentagono(0.16, -90);
        }
        difference() { circle(d = 1); circle(d = 0.89); }
    }
}
