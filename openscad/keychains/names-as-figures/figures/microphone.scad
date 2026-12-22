// Microfono
include <_shapes.scad>
module drawing() {
    soft(0.6, 0.8) {
        dot([0, 20], 23);
        translate([-9.5, 7]) square([19, 6]);
        hull() { translate([-8.5, 5]) square([17, 4]); translate([-5.5, -28]) square([11, 5]); }
    }
}
module figure() scale(0.7731) translate([-0.00, -1.75]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, -26.1, 270];   // argolla: x, y, hacia donde sale
figure();
