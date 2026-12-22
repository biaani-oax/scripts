// Pulpito
include <_shapes.scad>
module drawing() {
    oval([0, 11], 29, 27);
    hull() { oval([0, 4], 25, 12); oval([0, -4], 25, 8); }
    both() {
        limb([[9, 0], [16, -3], [20, -2], [21.5, 2]], [8, 6.5, 5.5, 4.5]);
        limb([[8, -4], [14, -10], [19, -11.5], [22, -9]], [8, 6.5, 5.5, 4.5]);
        limb([[4, -5], [6, -13], [10, -17.5], [14.5, -17.5]], [8, 6.5, 5.5, 4.5]);
        limb([[0, -5], [1.5, -13], [2.8, -18]], [7, 6, 5]);
    }
}
module figure() scale(0.9485) translate([-0.00, -2.00]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [0.0, 20.4, 90];   // argolla: x, y, hacia dónde sale
figure();
