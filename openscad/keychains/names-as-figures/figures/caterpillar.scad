// Gusanito
include <_shapes.scad>
module drawing() {
    soft(0.5, 0.8) {
        for (i = [0:4]) dot([-22 + 10.5 * i, i % 2 ? 0.8 : -0.8], 15);
        dot([32, 2.5], 20);                                               // cabeza
        limb([[29, 10], [27, 16]], [4, 5]); limb([[35, 10], [37.5, 16]], [4, 5]);   // antenas
        translate([-26, -8]) square([56, 6]);
    }
}
module figure() scale(0.6434) translate([-6.25, -5.10]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [-18.2, 0.6, 90];   // argolla: x, y, hacia donde sale
figure();
