// Catarina
include <_shapes.scad>
module drawing() {
    soft(0.6, 1) {
        oval([0, -3], 40, 36);
        oval([0, 13], 22, 17);                                            // cabeza
        both() limb([[5, 18], [7, 23], [11, 26]], [5, 4, 5]);             // antenas
    }
}
module figure() scale(0.9294) translate([-0.00, -3.75]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 15.6, 90];   // argolla: x, y, hacia donde sale
figure();
