// Margarita
include <_shapes.scad>
module drawing() {
    soft(0.4, 0.6) { for (a = [0:360 / 7:359]) rotate(a + 90) oval([14.5, 0], 19, 13); circle(d = 20); }
}
module figure() scale(0.9784) translate([-0.00, -0.96]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 21.6, 90];   // argolla: x, y, hacia donde sale
figure();
