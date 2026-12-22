// Mariposa
include <_shapes.scad>
module drawing() {
    soft(0.8, 1) {
        both() {
            hull() { dot([3, 4], 8); oval([16, 12], 16, 15); dot([20, 5], 7); }
            hull() { dot([3, 0], 8); dot([18, -1], 8); oval([14, -9], 17, 14); }
            limb([[0, 9], [2, 16], [6, 21]], [5, 4, 4.4]);                // antenas
        }
        limb([[0, 11], [0, -13.5]], [7, 6]);
    }
}
module figure() scale(0.9584) translate([-0.00, -3.35]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [15.3, 14.5, 75];   // argolla: x, y, hacia donde sale
figure();
