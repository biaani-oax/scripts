// Lightstick de K-pop (original)
module estrella(R, r) polygon([for (i = [0:9]) let(q = i % 2 ? r : R, a = 90 + 36 * i) [q * cos(a), q * sin(a)]]);
module globo() translate([0, 0.18]) circle(d = 0.64);
module mango() capsula([0, -0.20], [0, -0.41], 0.18);
module silueta_u() { globo(); mango(); translate([-0.15, -0.22]) square([0.30, 0.12]); }
module tapa_u() difference() {
    silueta_u();
    translate([0, 0.18]) estrella(0.24, 0.11);
    translate([-0.2, -0.20]) square([0.4, 0.05]);
}
