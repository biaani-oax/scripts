// Mariposa
include <_shapes.scad>
module drawing() {
    soft(0.6, 0.8) {
        both() {
            hull() { dot([2.5, 4], 6); oval([17, 14.5], 15, 15); dot([20, 8], 8); }
            hull() { dot([2.5, 0], 6); oval([13, -10], 14, 13); }
            limb([[0, 10], [2, 17], [6.5, 23.5]], [4.4, 3.8, 4.4]);           // antenas
        }
        limb([[0, 11], [0, -15]], [6.5, 5]);
    }
}
module figure() scale(0.9388) translate([-0.00, -4.10]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [16.0, 15.4, 70];   // argolla: x, y, hacia dónde sale
figure();
