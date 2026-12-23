// Tulipan
include <_shapes.scad>
module drawing() {
    soft(1, 1) {
        hull() { both() dot([12, 14], 9); oval([0, 6], 34, 22); }
        polygon([[-16.5, 14], [-14.5, 27], [-6.5, 19], [0, 28], [6.5, 19], [14.5, 27], [16.5, 14]]);
        limb([[0, 0], [0, -22]], 7);
        both() hull() { dot([2, -21], 7); oval([11, -12], 9, 17, -28); }  // hojas
        both() dot([6, -20], 9);
    }
}
module figure() scale(0.8714) translate([-0.00, -0.90]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 21.9, 90];   // argolla: x, y, hacia donde sale
figure();
