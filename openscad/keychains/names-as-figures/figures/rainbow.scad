// Arcoiris con nubes
include <_shapes.scad>
module drawing() {
    soft(0.8, 1) {
        difference() {
            intersection() { circle(d = 46); translate([-30, 0]) square([60, 30]); }
            intersection() { circle(d = 13); translate([-30, -1]) square([60, 30]); }
        }
        both() { dot([10, -2], 10); dot([16.5, 1], 13); dot([23.5, -1.5], 11); translate([9, -7]) square([15, 6]); }   // nubes
        translate([-12, -7]) square([24, 5]);
    }
}
module figure() scale(0.7932) translate([-0.00, -8.00]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 11.1, 90];   // argolla: x, y, hacia donde sale
figure();
