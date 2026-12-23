// Panquecito con cereza
include <_shapes.scad>
module drawing() {
    soft(1, 1) {
        polygon([[-19, 1], [19, 1], [15, -19], [-15, -19]]);
        hull() both() dot([16, 4], 12);
        hull() both() dot([10, 11], 11);
        hull() both() dot([4, 17], 9);
        dot([0, 23], 9);
    }
}
module figure() scale(0.9893) translate([-0.00, -4.25]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 22.0, 90];   // argolla: x, y, hacia donde sale
figure();
