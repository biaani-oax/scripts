// Dinosaurio cuello largo
include <_shapes.scad>
module drawing() {
    soft(0.4, 0.8) {
        hull() { oval([3, 0], 28, 19); dot([-5, 1], 15); }
        limb([[-5, 2], [-13, 9], [-14, 18], [-15.5, 24]], [15, 10, 8.5, 8.5]);   // cuello
        hull() { dot([-15.5, 25], 10); dot([-21.5, 23.5], 7.5); }         // cabeza
        limb([[12, 0], [21, -2.5], [27, 1], [30, 8]], [15, 10, 7, 4.5]);  // cola
        for (x = [-6, 13]) limb([[x, -3], [x, -14]], 7.5);                // patas
        for (p = [[-5.5, 9.3, 25], [2.5, 10.6, 0], [10.5, 9, -22]])       // picos
            translate([p[0], p[1]]) rotate(p[2]) polygon([[-4, -3], [4, -3], [0, 4.5]]);
    }
}
module figure() scale(0.8000) translate([-3.50, -6.12]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [-15.2, 17.9, 90];   // argolla: x, y, hacia dónde sale
figure();
