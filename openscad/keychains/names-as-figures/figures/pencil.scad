// Lapiz
include <_shapes.scad>
module drawing() {
    soft(0.8, 0) {
        translate([-24, -8]) square([46, 16]);
        polygon([[20, -8], [20, 8], [36, 1.5], [36, -1.5]]);
        hull() { translate([-26, -8.5]) square([4, 17]); dot([-28, 4], 9); dot([-28, -4], 9); }   // goma
    }
}
module figure() scale(0.6715) translate([-1.75, -0.00]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [-23.7, 0.0, 180];   // argolla: x, y, hacia donde sale
figure();
