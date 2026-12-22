// Fantasmita
include <_shapes.scad>
module drawing() {
    soft(1.2, 1.2) difference() {
        union() {
            dot([0, 8], 32);
            translate([-16, -17]) square([32, 25]);
            both() limb([[13, 2], [19, 3], [21.5, 7]], [9, 7, 5.5]);  // manitas
        }
        for (x = [-10.7, 0, 10.7]) oval([x, -17], 5.4, 9);            // olas de abajo
    }
}
module figure() scale(0.9486) translate([-0.00, -3.50]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [0.0, 18.5, 90];   // argolla: x, y, hacia dónde sale
figure();
