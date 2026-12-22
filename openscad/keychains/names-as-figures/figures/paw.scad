// Huella de perro o gato
include <_shapes.scad>
module drawing() {
    soft(0.5, 0.6) {
        hull() { oval([0, -2], 24, 18); both() dot([14, -9.5], 13); }
        both() {
            oval([6.6, 11.5], 11, 16.5, -4);
            oval([18, 4.5], 10.5, 15, -20);
            limb([[8, -6], [16, 1]], 8);
        }
    }
}
module figure() scale(0.9764) translate([-0.00, -1.87]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [6.8, 16.0, 80];   // argolla: x, y, hacia donde sale
figure();
