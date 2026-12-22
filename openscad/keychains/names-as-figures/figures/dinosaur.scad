// Estegosaurio
include <_shapes.scad>
module drawing() {
    soft(0.5, 1) {
        intersection() { oval([0, -10], 46, 42); translate([-30, -10]) square([60, 40]); }     // lomo
        hull() { dot([-18, -4], 12); dot([-27, -4.5], 10); }              // cabeza
        limb([[16, -4], [25, -5], [32, -3]], [13, 9, 5.5]);               // cola
        for (p = [[-14.5, 5, 38, 10], [-5.5, 9.5, 14, 12], [5.5, 9.5, -14, 12], [14.5, 5, -38, 10]])
            translate([p[0], p[1]]) rotate(p[2]) polygon([[-p[3] / 2, -2], [p[3] / 2, -2], [p[3] / 2, 2], [0, p[3] * 0.85], [-p[3] / 2, 2]]);
        for (x = [-11.5, 11.5]) translate([x - 6, -15]) square([12, 8]);  // patas
    }
}
module figure() scale(0.6892) translate([-1.38, -2.04]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [-0.9, 8.2, 90];   // argolla: x, y, hacia donde sale
figure();
