// Cola de sirena
include <_shapes.scad>
module drawing() {
    soft(1, 1.5) {
        limb([[-24, -2], [-10, 0], [4, 1], [14, 0]], [21, 19, 13, 9]);
        translate([12, 0]) for (m = [0, 1]) mirror([0, m]) hull() { dot([0, 0], 8); dot([13, 12], 7); dot([17, 5], 5); }
    }
}
module figure() scale(0.6970) translate([1.50, -0.00]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [-15.7, 5.2, 90];   // argolla: x, y, hacia donde sale
figure();
