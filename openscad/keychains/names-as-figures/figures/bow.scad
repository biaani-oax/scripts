// Mono
include <_shapes.scad>
module drawing() {
    soft(1, 1) {
        both() hull() { dot([5, 0], 9); dot([20, 9], 11); dot([20, -7], 11); }
        oval([0, 0], 13, 14);
        both() hull() { dot([3, -4], 7); dot([11, -15], 7); dot([16, -11.5], 6); }   // listones
    }
}
module figure() scale(0.9020) translate([-0.00, 2.00]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 7.2, 90];   // argolla: x, y, hacia donde sale
figure();
