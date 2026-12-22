// Huella de perro o gato
include <_shapes.scad>
module drawing() {
    soft(0.5, 0.6) {
        hull() { oval([0, -3], 22, 17); both() dot([9.5, -10.5], 11.5); }
        both() {
            oval([6.6, 10.5], 10.6, 16.5, -4);
            oval([17, 2.5], 10, 16, -26);
            limb([[8, -6], [15, 0]], 7);
        }
    }
}
module figure() scale(1.0134) translate([-0.00, -1.24]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [7.4, 16.8, 80];   // argolla: x, y, hacia dónde sale
figure();
