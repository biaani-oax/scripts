// Nopalito en maceta
include <_shapes.scad>
module drawing() {
    soft(1, 1) {
        limb([[0, -8], [0, 14]], 16);
        limb([[0, -1], [14.5, -0.5], [18, 3], [18, 10]], [9, 9, 9.5, 9.5]);
        limb([[0, 3], [-14.5, 3.5], [-18, 7], [-18, 15]], [9, 9, 9.5, 9.5]);
        for (a = [20, 90, 160]) dot([5.5 * cos(a), 23 + 4 * sin(a)], 7.5);   // flor
        dot([0, 22], 7);
        translate([-14, -12]) square([28, 6]);                            // maceta
        polygon([[-12, -11], [12, -11], [9.5, -23], [-9.5, -23]]);
    }
}
module figure() scale(0.9997) translate([0.00, -3.87]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [0.0, 25.6, 90];   // argolla: x, y, hacia dónde sale
figure();
