// Peon
include <_shapes.scad>
module drawing() {
    soft(0.8, 1) {
        dot([0, 15], 21);
        hull() both() dot([9, 4], 5.5);
        hull() { both() dot([4.5, 3], 6); both() dot([10, -11], 6); }
        hull() both() dot([14, -13], 6);
        hull() both() dot([16.5, -19.5], 9);
    }
}
module figure() scale(0.9293) translate([-0.00, -0.75]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 22.1, 90];   // argolla: x, y, hacia donde sale
figure();
