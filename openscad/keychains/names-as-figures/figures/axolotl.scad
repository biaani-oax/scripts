// Ajolote visto desde arriba
include <_shapes.scad>
module drawing() {
    soft(0.5, 0.5) {
        oval([0, 9], 29, 20);                                             // cabeza
        both() {
            limb([[10, 15], [14.5, 20], [16, 26]], [6.5, 5, 4.6]);        // branquias
            limb([[11, 12], [18, 15.5], [23, 20]], [6.5, 5, 4.6]);
            limb([[12, 8], [19, 8.5], [25.5, 11]], [6.5, 5, 4.6]);
            limb([[6, -5], [12, -5], [16.5, -8.5]], [6.5, 6, 6]);         // patas
            limb([[5, -14], [11, -15], [15.5, -18.5]], [6.5, 6, 6]);
        }
        hull() { oval([0, -1], 15, 10); oval([0, -9], 17, 14); oval([0, -15], 13, 9); }
        limb([[0, -15], [0, -23], [3, -29], [9, -31]], [13, 10.5, 8, 5]); // cola
    }
}
module figure() scale(0.8274) translate([-0.00, 2.67]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [0.0, 17.1, 90];   // argolla: x, y, hacia dónde sale
figure();
