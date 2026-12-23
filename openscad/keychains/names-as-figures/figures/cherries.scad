// Cerezas
include <_shapes.scad>
module drawing() {
    soft(0.8, 1) {
        both() { dot([10.5, -9], 20); dot([7.5, -8], 18); }
        limb([[-10, -2], [-7, 8], [0, 17]], [6, 4.6, 5]);
        limb([[10, -2], [7, 8], [0, 17]], [6, 4.6, 5]);
        hull() { dot([1, 17], 4.5); oval([11, 19], 13, 10, 12); dot([20, 22], 3); }   // hoja
        limb([[0, 16], [-2, 21]], 5);
    }
}
module figure() scale(1.0954) translate([-0.50, -2.54]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [-3.3, 21.3, 110];   // argolla: x, y, hacia dónde sale
figure();
