// Torre
include <_shapes.scad>
module drawing() {
    soft(0.7, 0.7) {
        difference() { translate([-15, 8]) square([30, 16]); both() translate([4.2, 19]) square([4.6, 8]); }
        hull() { translate([-11, 6]) square([22, 4]); translate([-13, -14]) square([26, 3]); }
        hull() both() dot([15.5, -13], 5);
        hull() both() dot([17.5, -19.5], 9);
    }
}
module figure() scale(0.9583) translate([-0.00, -0.00]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 22.0, 90];   // argolla: x, y, hacia donde sale
figure();
