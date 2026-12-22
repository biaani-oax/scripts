// Fantasmita
include <_shapes.scad>
module drawing() {
    soft(1.2, 1.2) difference() {
        hull() { dot([0, 8], 32); both() dot([15.5, -4], 10); translate([-22, -17]) square([44, 7]); }
        for (x = [-14.6, 0, 14.6]) oval([x, -17.5], 6, 8);                // olas de abajo
    }
}
module figure() scale(1.0455) translate([-0.00, -3.50]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 20.4, 90];   // argolla: x, y, hacia donde sale
figure();
