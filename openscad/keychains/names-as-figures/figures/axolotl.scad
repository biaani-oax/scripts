// Carita de ajolote
include <_shapes.scad>
module drawing() {
    soft(0.6, 0.6) {
        hull() { oval([0, 1], 34, 25); oval([0, -4], 36, 19); }           // cabeza
        both() {                                                          // branquias
            limb([[11, 8], [16, 13.5], [20.5, 16]], [8, 7, 6]);
            limb([[14, 3], [21, 6], [26.5, 7]], [8, 7, 6]);
            limb([[14, -4], [22, -3.5], [27.5, -4.5]], [8, 7, 6]);
        }
    }
}
module figure() scale(0.7541) translate([-0.00, -2.75]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 7.4, 90];   // argolla: x, y, hacia donde sale
figure();
