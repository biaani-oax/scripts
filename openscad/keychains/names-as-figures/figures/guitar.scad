// Guitarra
include <_shapes.scad>
module drawing() {
    soft(0.6, 1.5) {
        oval([0, -14], 27, 24);
        oval([0, 1], 21, 18);
        translate([-3.8, 0]) square([7.6, 36]);                           // brazo
        hull() { translate([-4, 32]) square([8, 3]); translate([-6, 36]) square([12, 11]); }
    }
}
module figure() scale(0.6302) translate([-0.00, -10.50]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 22.4, 90];   // argolla: x, y, hacia donde sale
figure();
