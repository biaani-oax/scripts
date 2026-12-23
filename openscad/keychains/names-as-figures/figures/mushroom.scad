// Honguito
include <_shapes.scad>
module drawing() {
    soft(1.5, 1.5) {
        intersection() { oval([0, 0], 46, 46); translate([-30, 0]) square([60, 30]); }
        hull() both() dot([18.8, 0.5], 8);
        hull() { both() dot([5, 0], 8); both() dot([6.5, -15], 9); }  // tallo
    }
}
module figure() scale(1.0016) translate([-0.00, -1.75]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [-0.0, 20.3, 90];   // argolla: x, y, hacia dónde sale
figure();
