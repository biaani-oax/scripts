// Gusano largo
include <_shapes.scad>
module drawing() {
    soft(0.5, 0.8) {
        limb([[-34, -5], [-25, 3], [-13, -4], [0, 3.5], [13, -4], [25, 2], [33, 4]], [8, 13, 14, 14, 14, 15, 19]);
        limb([[31, 11], [29.5, 17]], [4, 5]); limb([[36, 11], [38.5, 16.5]], [4, 5]);   // antenas
    }
}
module figure() scale(0.5715) translate([-2.25, -4.25]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [-1.3, 3.0, 90];   // argolla: x, y, hacia donde sale
figure();
