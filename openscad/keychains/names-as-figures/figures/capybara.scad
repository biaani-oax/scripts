// Capibara
include <_shapes.scad>
module drawing() {
    soft(1, 1) {
        hull() { dot([15, 1], 24); dot([2, 1], 22); translate([-7, -11]) square([32, 5]); }    // cuerpo
        hull() { dot([-8, 10], 15); dot([-22, 9], 9); dot([-22.5, 2], 9); dot([-6, 0], 18); }  // cabeza cuadrada
        dot([-6, 18], 6.5);                                               // oreja
        for (x = [-8, 15]) translate([x, -15]) square([9.5, 9]);          // patas cortas
    }
}
module figure() scale(0.8519) translate([-0.00, -3.12]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [11.9, 7.6, 90];   // argolla: x, y, hacia donde sale
figure();
