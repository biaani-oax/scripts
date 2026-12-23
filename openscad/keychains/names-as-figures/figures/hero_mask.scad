// Antifaz de superheroe
include <_shapes.scad>
module drawing() {
    soft(1, 1.5) difference() {
        both() hull() { dot([4, 2], 15); dot([15, 5], 15); dot([24, 11], 4); dot([12, -4], 13); }
        translate([0, -12]) rotate(45) square(9, center = true);
    }
}
module figure() scale(0.8847) translate([-0.00, -1.25]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 6.6, 90];   // argolla: x, y, hacia donde sale
figure();
