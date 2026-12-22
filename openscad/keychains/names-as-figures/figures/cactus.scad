// Cactus redondito en maceta
include <_shapes.scad>
module drawing() {
    soft(1, 1.2) {
        oval([0, 7], 30, 28);
        both() limb([[12, 3], [18.5, 5], [19.5, 12]], [9, 9, 9]);         // brazos
        for (a = [20, 90, 160]) dot([5 * cos(a), 23 + 3.5 * sin(a)], 7.5);   // flor
        dot([0, 21.5], 8);
        translate([-22, -9]) square([44, 8]);                             // maceta
        polygon([[-20, -8], [20, -8], [17, -20], [-17, -20]]);
    }
}
module figure() scale(0.9155) translate([-0.00, -5.12]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [0.0, 21.4, 90];   // argolla: x, y, hacia donde sale
figure();
