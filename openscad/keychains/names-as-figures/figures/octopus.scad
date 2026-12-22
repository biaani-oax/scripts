// Pulpito
include <_shapes.scad>
module drawing() {
    soft(0.8, 0.8) {
        oval([0, 7], 32, 30);
        hull() { oval([0, 0], 30, 14); translate([-20, -11]) square([40, 5]); }
        for (x = [-19.5, -11.7, -3.9, 3.9, 11.7, 19.5]) limb([[x * 0.9, -6], [x, -14]], [8, 7]);   // tentaculos
    }
}
module figure() scale(1.0001) translate([-0.00, -2.25]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 19.3, 90];   // argolla: x, y, hacia donde sale
figure();
