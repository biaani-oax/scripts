// Corona
include <_shapes.scad>
module drawing() {
    soft(0.8, 1) {
        polygon([[-21, -13], [21, -13], [24, 9], [12, 1], [0, 15], [-12, 1], [-24, 9]]);
        both() dot([23.5, 9.5], 7); dot([0, 15.5], 8);
        both() dot([12, 3], 6);
    }
}
module figure() scale(0.8519) translate([-0.00, -3.25]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 13.0, 90];   // argolla: x, y, hacia donde sale
figure();
