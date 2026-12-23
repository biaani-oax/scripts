// Explosion de comic (POW)
include <_shapes.scad>
module drawing() {
    soft(0.8, 1.2) polygon([for (i = [0:23]) let (a = 15 * i + 7.5, q = i % 2 ? 0.8 : [1, 0.93, 1.03, 0.95][(i / 2) % 4])
        [25 * q * cos(a), 18.5 * q * sin(a)]]);
}
module figure() scale(0.9395) translate([0.31, -0.21]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.3, 13.9, 90];   // argolla: x, y, hacia donde sale
figure();
