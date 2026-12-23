// Escudo de superheroe
include <_shapes.scad>
module drawing() {
    soft(1, 1) polygon(concat(
        [[-20, 18], [-10, 17], [0, 22], [10, 17], [20, 18]],
        [for (t = [0:0.05:1]) [20 * cos(90 * t) + 1.5 * sin(180 * t), 4 - 28 * sin(90 * t)]],
        [for (t = [0.95:-0.05:0]) [-20 * cos(90 * t) - 1.5 * sin(180 * t), 4 - 28 * sin(90 * t)]]));
}
module figure() scale(1.0027) translate([-0.00, 1.06]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 21.6, 90];   // argolla: x, y, hacia donde sale
figure();
