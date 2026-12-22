// Capibara de lado, con su naranja en la cabeza
include <_shapes.scad>
module drawing() {
    soft(0.8, 1.5) {
        hull() { dot([15, 0], 23); dot([4, 1], 21); dot([-4, 0], 19); }   // cuerpo
        hull() { dot([-4, 5], 16); dot([-10, 9], 14); }                   // cuello
        hull() { dot([-9, 11.5], 14); dot([-23, 11.5], 8); dot([-23.5, 6.5], 8); dot([-11, 6.5], 10); }   // hocico cuadrado
        dot([-4.5, 18.5], 6);                                             // oreja
        for (x = [-7.5, 19]) limb([[x, -4], [x, -14.5]], 7.5);            // patas cortas
    }
    soft(0, 0.6) {
        dot([-14, 22], 9.5);                                              // naranja
        limb([[-14, 24], [-11.5, 28.5]], [4, 4]);
        translate([-17, 14]) square([6, 6]);
    }
}
module figure() scale(0.8519) translate([0.50, -6.13]) drawing();   // 46 mm de ancho, centrada
function ring_at() = [8.1, 3.7, 90];   // argolla: x, y, hacia dónde sale
figure();
