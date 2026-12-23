// Rayo
include <_shapes.scad>
module drawing() {
    soft(1, 1) polygon([[-4, 27], [13, 27], [5, 8], [16, 8], [-9, -27], [-3, -3], [-15, -3]]);
}
module figure() scale(0.9176) translate([-0.24, -1.93]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [3.4, 22.1, 90];   // argolla: x, y, hacia donde sale
figure();
